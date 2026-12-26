"""Idempotent, batched, clip-FPS-aware timeline assembly & subtitle generation."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .beat_detect import BeatDetector
from .resolve_bridge import ResolveBridge
from .schemas import EditPlanSchema
from .subtitles import SubtitleEngine

PLATFORM_PRESETS: dict[str, dict[str, Any]] = {
    "instagram_reel": {"label": "Instagram Reel (9:16)", "width": 1080, "height": 1920, "fps": 50.0},
    "youtube_16_9": {"label": "YouTube (16:9)", "width": 1920, "height": 1080, "fps": 24.0},
    "corporate_16_9": {"label": "Corporate (16:9)", "width": 1920, "height": 1080, "fps": 50.0},
}

PACING_PRESETS: dict[str, dict[str, Any]] = {
    "fast_reel": {"label": "Fast Reel (1.2s - 2.4s cuts)", "min_sec": 1.2, "max_sec": 2.4, "default_sec": 1.8},
    "balanced": {"label": "Balanced (2.2s - 4.0s cuts)", "min_sec": 2.2, "max_sec": 4.0, "default_sec": 3.0},
    "cinematic": {"label": "Cinematic (3.5s - 6.5s cuts)", "min_sec": 3.5, "max_sec": 6.5, "default_sec": 4.8},
}


ASSEMBLY_HASH_KEYS: tuple[str, ...] = (
    "platform",
    "fps",
    "width",
    "height",
    "target_bin",
    "pacing",
    "shots",
    "snap_to_beat",
    "music_path",
    "timeline_name",
)


def compute_plan_hash(plan: dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 hash of assembly-relevant plan keys only."""
    clean = {k: plan[k] for k in ASSEMBLY_HASH_KEYS if k in plan}
    canonical = json.dumps(clean, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def is_video_clip(mpi: Any) -> bool:
    """Return True if a MediaPoolItem is a real video/still visual clip (not audio-only or timeline)."""
    ctype = str(mpi.GetClipProperty("Type") or "").strip().lower()
    if ctype in ("timeline", "audio", "sound"):
        return False
    res = str(mpi.GetClipProperty("Resolution") or "").strip()
    vcodec = str(mpi.GetClipProperty("Video Codec") or "").strip()
    if not res and not vcodec and ctype:
        return False
    if res in ("0x0", ""):
        return False
    return True


def clip_source_fps(mpi: Any, fallback_fps: float) -> float:
    """Read a clip's own FPS property cleanly, falling back to timeline FPS if unavailable."""
    raw = mpi.GetClipProperty("FPS")
    try:
        val = float(raw)
        return val if val > 0 else fallback_fps
    except (TypeError, ValueError):
        return fallback_fps


class TimelineBuilder:
    """Assembles Resolve timelines idempotently from an edit-plan dict."""

    def __init__(self, bridge: ResolveBridge) -> None:
        self.bridge = bridge

    @staticmethod
    def _find_bin(mp: Any, bin_name: str | None) -> Any:
        root = mp.GetRootFolder()
        if not bin_name or bin_name.lower() == root.GetName().lower():
            return root
        target_l = bin_name.strip().lower()

        def _search(folder: Any, prefix: str) -> Any | None:
            fname = folder.GetName()
            fpath = fname if not prefix else f"{prefix}/{fname}"
            if fname.lower() == target_l or fpath.lower() == target_l:
                return folder
            for sub in folder.GetSubFolderList() or []:
                hit = _search(sub, fpath)
                if hit is not None:
                    return hit
            return None

        found = _search(root, "")
        if found is None:
            raise RuntimeError(f"Media Pool bin '{bin_name}' not found.")
        return found

    @staticmethod
    def verify_timeline_against_plan(
        tl: Any,
        expected_shots: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Read back V1 items from Resolve and verify count and clip names match the executed plan."""
        actual_items = tl.GetItemListInTrack("video", 1) or []
        expected_v1 = [s for s in expected_shots if int(s.get("track_index", 1)) == 1]
        mismatches: list[str] = []

        if len(actual_items) != len(expected_v1):
            mismatches.append(f"V1 clip count mismatch: expected {len(expected_v1)}, found {len(actual_items)}.")

        for idx, (exp, act) in enumerate(zip(expected_v1, actual_items)):
            exp_name = str(exp.get("clip_name") or exp.get("name") or "")
            act_name = str(act.GetName() or "")
            if exp_name and act_name and exp_name != act_name:
                mismatches.append(f"Slot #{idx}: expected clip '{exp_name}', found '{act_name}'.")

        return {
            "verified": len(mismatches) == 0,
            "expected_v1_count": len(expected_v1),
            "actual_v1_count": len(actual_items),
            "mismatches": mismatches,
        }

    @staticmethod
    def _get_plan_marker_hash(tl: Any) -> str | None:
        markers = tl.GetMarkers() or {}
        for info in markers.values():
            if isinstance(info, dict):
                cd = str(info.get("customData") or "")
                if cd.startswith("plan_hash:"):
                    return cd.split("plan_hash:", 1)[1]
        return None

    @staticmethod
    def _has_plan_marker(tl: Any, plan_hash: str) -> bool:
        return TimelineBuilder._get_plan_marker_hash(tl) == plan_hash

    @staticmethod
    def _clear_timeline_tracks(tl: Any) -> int:
        to_delete: list[Any] = []
        for kind in ("video", "audio"):
            for tr in range(1, int(tl.GetTrackCount(kind) or 0) + 1):
                to_delete.extend(tl.GetItemListInTrack(kind, tr) or [])
        if to_delete:
            tl.DeleteClips(to_delete, False)
        markers = tl.GetMarkers() or {}
        for info in list(markers.values()):
            if isinstance(info, dict):
                cd = str(info.get("customData") or "")
                if cd.startswith("plan_hash:"):
                    tl.DeleteMarkerByCustomData(cd)
        return len(to_delete)

    def build_from_plan(
        self,
        plan: dict[str, Any],
        backup_first: bool = True,
        strict_missing_clips: bool = False,
    ) -> dict[str, Any]:
        """Build or update a timeline idempotently using one batched AppendToTimeline call."""
        EditPlanSchema.model_validate(plan)
        plan_hash = compute_plan_hash(plan)
        rebuild = bool(plan.get("rebuild", False))

        # Run heavy audio beat analysis BEFORE acquiring bridge.run_locked
        beat_info = None
        if plan.get("snap_to_beat") and plan.get("music_path"):
            mpath = Path(str(plan["music_path"]))
            if mpath.exists():
                beat_info = BeatDetector.detect_beats(mpath)

        def _execute() -> dict[str, Any]:
            pm, proj, active_tl = self.bridge.get_project_and_timeline()
            mp = proj.GetMediaPool()

            platform_key = plan.get("platform", "instagram_reel")
            preset = PLATFORM_PRESETS.get(platform_key, PLATFORM_PRESETS["instagram_reel"])
            tl_fps = float(plan.get("fps") or preset["fps"])
            width = int(plan.get("width") or preset["width"])
            height = int(plan.get("height") or preset["height"])

            tl_name = plan.get("timeline_name") or f"AI_Edit_{platform_key}"
            tl = None
            for i in range(1, int(proj.GetTimelineCount() or 0) + 1):
                cand = proj.GetTimelineByIndex(i)
                if cand and cand.GetName() == tl_name:
                    tl = cand
                    break

            existing_hash = self._get_plan_marker_hash(tl) if tl else None
            if tl and existing_hash == plan_hash and not rebuild:
                return {
                    "success": True,
                    "skipped": True,
                    "reason": "plan_already_applied",
                    "plan_hash": plan_hash,
                    "timeline": tl.GetName(),
                }
            if tl and existing_hash is not None and existing_hash != plan_hash and not rebuild:
                return {
                    "success": False,
                    "skipped": True,
                    "plan_changed": True,
                    "reason": "plan_changed: pass rebuild",
                    "previous_plan_hash": existing_hash,
                    "plan_hash": plan_hash,
                    "timeline": tl.GetName(),
                }

            backup_info = None
            if backup_first and tl is not None:
                proj.SetCurrentTimeline(tl)
                backup_info = self.bridge.backup_active_timeline()

            if not tl:
                # Set project defaults when no timelines exist yet so CreateEmptyTimeline inherits FPS/resolution
                if int(proj.GetTimelineCount() or 0) == 0:
                    proj.SetSetting("timelineFrameRate", str(tl_fps))
                    proj.SetSetting("timelineResolutionWidth", str(width))
                    proj.SetSetting("timelineResolutionHeight", str(height))
                tl = mp.CreateEmptyTimeline(tl_name)
                if not tl:
                    raise RuntimeError(f"Could not create timeline '{tl_name}'.")
                tl.SetSetting("useCustomSettings", "1")
                tl.SetSetting("timelineResolutionWidth", str(width))
                tl.SetSetting("timelineResolutionHeight", str(height))
                tl.SetSetting("timelineFrameRate", str(tl_fps))
            elif rebuild:
                self._clear_timeline_tracks(tl)

            # Read back the actual timeline FPS and start frame Resolve accepted
            actual_tl_fps = float(tl.GetSetting("timelineFrameRate") or tl_fps)
            tl_start_frame = int(tl.GetStartFrame() or 0)

            proj.SetCurrentTimeline(tl)
            self.bridge.resolve.OpenPage("edit")

            target_bin = self._find_bin(mp, plan.get("target_bin"))
            all_clips = target_bin.GetClipList() or []
            video_clips = [c for c in all_clips if is_video_clip(c)]
            clip_by_name = {c.GetName(): c for c in all_clips}
            clip_by_id = {c.GetUniqueId(): c for c in all_clips}

            pacing = PACING_PRESETS.get(plan.get("pacing", "fast_reel"), PACING_PRESETS["fast_reel"])
            shots = list(plan.get("shots") or [])

            if not shots:
                rec_cursor = int(tl.GetStartFrame() or 0)
                for c in video_clips:
                    c_fps = clip_source_fps(c, tl_fps)
                    src_frames = max(1, int(round(pacing["default_sec"] * c_fps)))
                    rec_frames = max(1, int(round(pacing["default_sec"] * tl_fps)))
                    shots.append({
                        "clip_name": c.GetName(),
                        "source_start": 0,
                        "source_end": src_frames - 1,
                        "record_start": rec_cursor,
                        "track_index": 1,
                    })
                    rec_cursor += rec_frames

            if beat_info and beat_info.get("beats_sec"):
                shots = BeatDetector.snap_shots_to_beats(
                    shots,
                    beat_info["beats_sec"],
                    tl_fps=actual_tl_fps,
                    tl_start_frame=tl_start_frame,
                )

            append_specs: list[dict[str, Any]] = []
            prop_overrides: list[dict[str, float]] = []
            resolved_shots: list[dict[str, Any]] = []
            missing_clips: list[str] = []
            rec_cursor_actual = tl_start_frame

            for shot in shots:
                mpi = clip_by_id.get(shot.get("media_id")) or clip_by_name.get(
                    shot.get("clip_name") or shot.get("name", "")
                )
                if not mpi:
                    missing_clips.append(str(shot.get("clip_name") or shot.get("name") or shot.get("media_id") or "?"))
                    continue
                resolved_shots.append(shot)
                c_fps = clip_source_fps(mpi, actual_tl_fps)

                if "source_start_sec" in shot and "source_end_sec" in shot:
                    s_start = int(round(float(shot["source_start_sec"]) * c_fps))
                    s_end = int(round(float(shot["source_end_sec"]) * c_fps))
                    shot_dur_sec = max(0.04, float(shot["source_end_sec"]) - float(shot["source_start_sec"]))
                else:
                    s_start = int(shot.get("source_start", 0))
                    if "source_end" in shot:
                        s_end = int(shot["source_end"])
                    else:
                        s_end = s_start + max(1, int(round(pacing["default_sec"] * c_fps))) - 1
                    shot_dur_sec = max(1, s_end - s_start + 1) / max(1.0, c_fps)

                spec: dict[str, Any] = {
                    "mediaPoolItem": mpi,
                    "startFrame": s_start,
                    "endFrame": s_end + 1,
                    "mediaType": int(shot.get("media_type", 1)),
                    "trackIndex": int(shot.get("track_index", 1)),
                }
                if shot.get("record_start") is not None:
                    raw_rec = int(shot["record_start"])
                    # If plan's record_start is 0-based while Resolve timeline starts at e.g. 01:00:00:00,
                    # or if Resolve's actual FPS differs from plan FPS, place contiguously at actual cursor.
                    if raw_rec < tl_start_frame or abs(actual_tl_fps - tl_fps) > 0.05:
                        spec["recordFrame"] = rec_cursor_actual
                    else:
                        spec["recordFrame"] = raw_rec
                rec_cursor_actual += max(1, int(round(shot_dur_sec * actual_tl_fps)))

                append_specs.append(spec)
                prop_overrides.append({
                    k: (bool(shot[k]) if k in ("FlipX", "FlipY") else float(shot[k]))
                    for k in ("ZoomX", "ZoomY", "Pan", "Tilt", "RotationAngle", "AnchorPointX", "AnchorPointY", "Pitch", "Yaw", "FlipX", "FlipY")
                    if k in shot
                })

            if strict_missing_clips and missing_clips:
                raise RuntimeError(f"Missing clips in bin '{target_bin.GetName()}': {missing_clips}")

            placed_items = mp.AppendToTimeline(append_specs) if append_specs else []
            if append_specs and not placed_items:
                raise RuntimeError("Batched AppendToTimeline failed.")

            placed: list[dict[str, Any]] = []
            for item, props in zip(placed_items or [], prop_overrides):
                for pk, pv in props.items():
                    item.SetProperty(pk, pv)
                placed.append({
                    "name": item.GetName(),
                    "start": item.GetStart(),
                    "end": item.GetEnd(),
                })

            # Timeline.AddMarker uses timeline-relative frame offset (0 = timeline start, per Resolve README)
            tl.AddMarker(0, "Cyan", "AI Plan", f"hash={plan_hash}", 1, f"plan_hash:{plan_hash}")
            verification = self.verify_timeline_against_plan(tl, resolved_shots)
            pm.SaveProject()
            self.bridge.invalidate_cache()

            return {
                "success": True,
                "skipped": False,
                "rebuilt": rebuild,
                "plan_hash": plan_hash,
                "timeline": tl.GetName(),
                "resolution": f"{width}x{height}",
                "fps": tl_fps,
                "placed_shots": len(placed),
                "shots": placed,
                "missing_clips": missing_clips,
                "verification": verification,
                "beat_snap": beat_info,
                "backup": backup_info,
            }

        return self.bridge.run_locked(_execute)

    @staticmethod
    def _format_srt_time(seconds: float) -> str:
        ms = max(0, int(round(seconds * 1000)))
        hh, rem = divmod(ms, 3_600_000)
        mm, rem = divmod(rem, 60_000)
        ss, milli = divmod(rem, 1000)
        return f"{hh:02d}:{mm:02d}:{ss:02d},{milli:03d}"

    @classmethod
    def generate_srt(
        cls,
        script_text: str,
        total_duration_s: float,
        out_path: Path,
        words_per_cue: int = 4,
    ) -> Path:
        """Offline even-spacing fallback .srt generator (delegates to SubtitleEngine)."""
        SubtitleEngine.generate_srt_even_fallback(
            script_text, total_duration_s, out_path, words_per_cue=words_per_cue
        )
        return out_path

    @staticmethod
    def save_plan(plan: dict[str, Any], out_path: Path) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
        return out_path

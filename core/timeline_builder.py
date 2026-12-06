"""JSON-driven timeline assembly & subtitle generation for DaVinci Resolve."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .resolve_bridge import ResolveBridge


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


class TimelineBuilder:
    """Assembles Resolve timelines from a compact edit-plan.json without one-off scripts."""

    def __init__(self, bridge: ResolveBridge) -> None:
        self.bridge = bridge

    @staticmethod
    def _find_bin(mp: Any, bin_name: str | None) -> Any:
        root = mp.GetRootFolder()
        if not bin_name or bin_name == root.GetName():
            return root
        for sub in root.GetSubFolderList() or []:
            if sub.GetName().lower() == bin_name.lower():
                return sub
        raise RuntimeError(f"Media Pool bin '{bin_name}' not found.")

    def build_from_plan(self, plan: dict[str, Any], backup_first: bool = True) -> dict[str, Any]:
        """Build or populate a timeline from an edit-plan dictionary."""
        pm, proj, active_tl = self.bridge.get_project_and_timeline()
        mp = proj.GetMediaPool()

        backup_info = None
        if backup_first and active_tl:
            backup_info = self.bridge.backup_active_timeline()

        platform_key = plan.get("platform", "instagram_reel")
        preset = PLATFORM_PRESETS.get(platform_key, PLATFORM_PRESETS["instagram_reel"])
        fps = float(plan.get("fps") or preset["fps"])
        width = int(plan.get("width") or preset["width"])
        height = int(plan.get("height") or preset["height"])

        target_bin = self._find_bin(mp, plan.get("target_bin"))
        clips = target_bin.GetClipList() or []
        clip_by_name = {c.GetName(): c for c in clips}
        clip_by_id = {c.GetUniqueId(): c for c in clips}

        tl_name = plan.get("timeline_name") or f"AI_Edit_{platform_key}"
        tl = None
        for i in range(1, proj.GetTimelineCount() + 1):
            cand = proj.GetTimelineByIndex(i)
            if cand and cand.GetName() == tl_name:
                tl = cand
                break

        if not tl:
            tl = mp.CreateEmptyTimeline(tl_name)
            if not tl:
                raise RuntimeError(f"Could not create timeline '{tl_name}'.")
            tl.SetSetting("timelineResolutionWidth", str(width))
            tl.SetSetting("timelineResolutionHeight", str(height))
            tl.SetSetting("timelineFrameRate", str(fps))

        proj.SetCurrentTimeline(tl)
        self.bridge.resolve.OpenPage("edit")

        pacing = PACING_PRESETS.get(plan.get("pacing", "fast_reel"), PACING_PRESETS["fast_reel"])
        shots = plan.get("shots") or []

        # Auto-generate shot list from bin if shots array is omitted
        if not shots:
            default_frames = int(round(pacing["default_sec"] * fps))
            rec_cursor = int(tl.GetStartFrame() or 0)
            for c in clips:
                if c.GetClipProperty("Type") in ("Timeline",):
                    continue
                shots.append({
                    "clip_name": c.GetName(),
                    "source_start": 0,
                    "source_end": default_frames - 1,
                    "record_start": rec_cursor,
                    "track_index": 1,
                })
                rec_cursor += default_frames

        placed: list[dict[str, Any]] = []
        for idx, shot in enumerate(shots):
            mpi = clip_by_id.get(shot.get("media_id")) or clip_by_name.get(shot.get("clip_name") or shot.get("name", ""))
            if not mpi:
                continue
            spec: dict[str, Any] = {
                "mediaPoolItem": mpi,
                "startFrame": int(shot.get("source_start", 0)),
                "endFrame": int(shot.get("source_end", int(round(pacing["default_sec"] * fps)) - 1)) + 1,
                "mediaType": int(shot.get("media_type", 1)),
                "trackIndex": int(shot.get("track_index", 1)),
            }
            if shot.get("record_start") is not None:
                spec["recordFrame"] = int(shot["record_start"])

            items = mp.AppendToTimeline([spec])
            if not items:
                raise RuntimeError(f"AppendToTimeline failed on shot #{idx}: {mpi.GetName()}")
            item = items[0]
            for prop_k in ("ZoomX", "ZoomY", "Pan", "Tilt"):
                if prop_k in shot:
                    item.SetProperty(prop_k, float(shot[prop_k]))
            placed.append({
                "name": item.GetName(),
                "start": item.GetStart(),
                "end": item.GetEnd(),
                "track": spec["trackIndex"],
            })

        pm.SaveProject()
        return {
            "success": True,
            "timeline": tl.GetName(),
            "resolution": f"{width}x{height}",
            "fps": fps,
            "placed_shots": len(placed),
            "shots": placed,
            "backup": backup_info,
        }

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
        """Split a script or voiceover text into evenly paced .srt subtitle cues."""
        words = [w for w in re.split(r"\s+", script_text.strip()) if w]
        if not words:
            out_path.write_text("", encoding="utf-8")
            return out_path

        chunks = [" ".join(words[i : i + words_per_cue]) for i in range(0, len(words), words_per_cue)]
        step = max(0.4, total_duration_s / max(1, len(chunks)))
        lines: list[str] = []
        for idx, chunk in enumerate(chunks, start=1):
            t0 = (idx - 1) * step
            t1 = min(total_duration_s, idx * step - 0.04)
            if t1 <= t0:
                t1 = t0 + 0.35
            lines.append(f"{idx}\n{cls._format_srt_time(t0)} --> {cls._format_srt_time(t1)}\n{chunk}\n")

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text("\n".join(lines), encoding="utf-8")
        return out_path

    @staticmethod
    def save_plan(plan: dict[str, Any], out_path: Path) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
        return out_path

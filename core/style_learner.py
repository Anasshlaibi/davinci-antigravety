"""0-Token Edit Style Learner: extracts editing DNA from a finished Resolve timeline
and merges history/median/confidence metrics + EDIT-NOTES.md rules into clients/<client-id>/profile.json.
"""

from __future__ import annotations

import json
import math
import re
import statistics
from datetime import datetime
from pathlib import Path
from typing import Any

from .beat_detect import BeatDetector
from .resolve_bridge import ResolveBridge

ROOT_DIR = Path(__file__).resolve().parent.parent
CLIENTS_DIR = ROOT_DIR / "clients"
MAX_HISTORY_SAMPLES = 50


def _slug(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip()).strip("-").lower()


def _median(values: list[float]) -> float:
    return round(float(statistics.median(values)), 2) if values else 0.0


def _iqr(values: list[float]) -> float:
    if len(values) < 4:
        return round(max(values) - min(values), 2) if len(values) >= 2 else 0.0
    s = sorted(values)
    mid = len(s) // 2
    q1 = statistics.median(s[:mid])
    q3 = statistics.median(s[mid + (len(s) % 2):])
    return round(float(q3 - q1), 2)


def _compute_confidence(cut_values: list[float]) -> dict[str, Any]:
    n = len(cut_values)
    if n == 0:
        return {"score": 0.0, "level": "low", "samples": 0}
    med = max(0.2, float(statistics.median(cut_values)))
    iqr = _iqr(cut_values)
    # Consistency drops when IQR is large relative to median cut duration
    consistency = max(0.35, min(1.0, 1.0 - (iqr / (2.5 * med))))
    sample_factor = 1.0 - math.exp(-n / 4.0)
    score = round(min(1.0, max(0.05, sample_factor * consistency)), 2)
    level = "high" if score >= 0.75 else ("medium" if score >= 0.4 else "low")
    return {"score": score, "level": level, "samples": n}


class StyleLearner:
    """Inspects a completed DaVinci Resolve timeline and updates Client Brand Profiles."""

    def __init__(self, bridge: ResolveBridge, clients_dir: Path = CLIENTS_DIR) -> None:
        self.bridge = bridge
        self.clients_dir = clients_dir
        self.clients_dir.mkdir(parents=True, exist_ok=True)

    def list_clients(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        if not self.clients_dir.exists():
            return out
        for d in sorted(self.clients_dir.iterdir(), key=lambda p: p.name.lower()):
            pf = d / "profile.json"
            if d.is_dir() and pf.exists():
                try:
                    data = json.loads(pf.read_text(encoding="utf-8"))
                    out.append({
                        "client_id": d.name,
                        "client_name": data.get("client_name", d.name),
                        "profile": data,
                    })
                except Exception:
                    continue
        return out

    def get_profile(self, client_id: str) -> dict[str, Any]:
        cid = _slug(client_id)
        pf = self.clients_dir / cid / "profile.json"
        if not pf.exists():
            raise FileNotFoundError(f"Client profile '{cid}' not found.")
        return json.loads(pf.read_text(encoding="utf-8"))

    def create_profile(self, client_name: str, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
        cid = _slug(client_name)
        if not cid:
            raise ValueError("Client name must contain letters or numbers.")
        cdir = self.clients_dir / cid
        cdir.mkdir(parents=True, exist_ok=True)
        pf = cdir / "profile.json"
        if pf.exists():
            return json.loads(pf.read_text(encoding="utf-8"))

        base: dict[str, Any] = {
            "client_id": cid,
            "client_name": client_name.strip(),
            "brand_colors": {
                "primary": "#FF8A16",
                "secondary": "#1F2430",
                "surface": "#171A23",
                "text": "#FFFFFF",
            },
            "primary_font": "Inter",
            "secondary_font": "Kufam",
            "default_drx": "",
            "default_comp_templates": {
                "intro": "",
                "lower_third": "",
                "subtitle_style": "Bold Pop",
                "outro": "",
            },
            "target_aspect_ratio": "9:16",
            "platform": "instagram_reel",
            "render_preset": "reel_1080x1920_h264",
            "subtitle_language": "English",
            "pacing_rules": {
                "preset": "fast_reel",
                "avg_cut_sec": 2.0,
                "cuts_per_minute": 30.0,
                "hook_style": "Direct hook + crisp cuts",
                "sfx_intensity": "medium",
            },
            "learned_preferences": [],
            "learned_stats": {"samples_analyzed": 0, "confidence": {"score": 0.0, "level": "low", "samples": 0}},
        }
        if overrides:
            base.update(overrides)
        pf.write_text(json.dumps(base, indent=2, ensure_ascii=False), encoding="utf-8")
        return base

    def analyze_active_timeline(self) -> dict[str, Any]:
        """Extract objective pacing, track layout, Fusion/Color, and audio mix metrics."""
        _, proj, tl = self.bridge.get_project_and_timeline()
        if not tl:
            raise RuntimeError("No active timeline open in DaVinci Resolve.")

        fps = float(tl.GetSetting("timelineFrameRate") or 24.0)
        width = int(tl.GetSetting("timelineResolutionWidth") or 1920)
        height = int(tl.GetSetting("timelineResolutionHeight") or 1080)
        st = int(tl.GetStartFrame() or 0)
        en = int(tl.GetEndFrame() or 0)
        total_dur_s = round(max(0.01, (en - st) / fps), 2)

        v_tracks = int(tl.GetTrackCount("video") or 0)
        a_tracks = int(tl.GetTrackCount("audio") or 0)
        s_tracks = int(tl.GetTrackCount("subtitle") or 0)

        # 1. V1 Cut Pacing & Color Grade Patterns
        v1_items = tl.GetItemListInTrack("video", 1) or []
        v1_durs = [round(max(1, it.GetDuration()) / fps, 3) for it in v1_items]
        avg_cut = round(sum(v1_durs) / len(v1_durs), 2) if v1_durs else 0.0
        min_cut = round(min(v1_durs), 2) if v1_durs else 0.0
        max_cut = round(max(v1_durs), 2) if v1_durs else 0.0
        cuts_per_min = round((len(v1_durs) / max(0.1, total_dur_s)) * 60.0, 1) if v1_durs else 0.0

        if avg_cut <= 2.4:
            pacing_preset = "fast_reel"
        elif avg_cut <= 3.8:
            pacing_preset = "balanced"
        else:
            pacing_preset = "cinematic"

        node_counts: list[int] = []
        luts_used: set[str] = set()
        fusion_tools: dict[str, int] = {}
        fusion_comp_clips = 0

        for vt in range(1, v_tracks + 1):
            for it in (tl.GetItemListInTrack("video", vt) or []):
                fc = int(it.GetFusionCompCount() or 0)
                if fc > 0:
                    fusion_comp_clips += 1
                    comp = it.GetFusionCompByIndex(1)
                    if comp:
                        for tool in (comp.GetToolList(False) or {}).values():
                            reg = str(tool.GetAttrs("TOOLS_RegID") or "")
                            if reg and reg not in ("MediaIn", "MediaOut", "AudioDisplay"):
                                fusion_tools[reg] = fusion_tools.get(reg, 0) + 1
                if vt == 1:
                    ng = it.GetNodeGraph()
                    if ng:
                        n_nodes = int(ng.GetNumNodes() or 0)
                        node_counts.append(n_nodes)
                        for ni in range(1, n_nodes + 1):
                            lut = ng.GetLUT(ni)
                            if lut:
                                luts_used.add(str(lut))

        # 2. Graphics & Subtitle Tracks
        graphics_clips = 0
        for vt in range(2, v_tracks + 1):
            graphics_clips += len(tl.GetItemListInTrack("video", vt) or [])

        subtitle_cues = 0
        for si in range(1, s_tracks + 1):
            subtitle_cues += len(tl.GetItemListInTrack("subtitle", si) or [])

        # 3. Audio Track Layout & Level Offsets (Dialogue A1 vs SFX/Music A2+)
        dialogue_vols: list[float] = []
        music_vols: list[float] = []
        sfx_cues = 0
        music_clips = 0

        for at in range(1, a_tracks + 1):
            aitems = tl.GetItemListInTrack("audio", at) or []
            for it in aitems:
                vol = it.GetProperty("Volume")
                name_l = it.GetName().lower()
                is_music = any(k in name_l for k in ("music", "bgm", "song", ".mp3", "groove", "pop"))
                if at == 1 and not is_music:
                    if isinstance(vol, (int, float)):
                        dialogue_vols.append(float(vol))
                elif is_music:
                    music_clips += 1
                    if isinstance(vol, (int, float)):
                        music_vols.append(float(vol))
                else:
                    sfx_cues += 1

        dlg_db = round(sum(dialogue_vols) / len(dialogue_vols), 2) if dialogue_vols else 0.0
        mus_db = round(sum(music_vols) / len(music_vols), 2) if music_vols else -18.0
        db_offset = round(dlg_db - mus_db, 2)

        aspect = "9:16" if height > width else "16:9"
        sfx_intensity = "high" if sfx_cues >= 8 else ("medium" if sfx_cues >= 3 else "low")

        return {
            "analyzed_at": datetime.now().isoformat(timespec="seconds"),
            "project": proj.GetName(),
            "timeline": tl.GetName(),
            "resolution": f"{width}x{height}",
            "aspect_ratio": aspect,
            "fps": fps,
            "duration_seconds": total_dur_s,
            "pacing": {
                "preset": pacing_preset,
                "v1_shots": len(v1_durs),
                "avg_cut_sec": avg_cut,
                "min_cut_sec": min_cut,
                "max_cut_sec": max_cut,
                "cuts_per_minute": cuts_per_min,
            },
            "track_layout": {
                "video_tracks": v_tracks,
                "audio_tracks": a_tracks,
                "subtitle_tracks": s_tracks,
                "graphics_clips": graphics_clips,
                "subtitle_cues": subtitle_cues,
                "sfx_cues": sfx_cues,
                "music_clips": music_clips,
                "sfx_intensity": sfx_intensity,
            },
            "grade_and_fusion": {
                "avg_color_nodes": round(sum(node_counts) / len(node_counts), 1) if node_counts else 0.0,
                "luts_used": sorted(luts_used),
                "fusion_comp_clips": fusion_comp_clips,
                "fusion_tools": fusion_tools,
            },
            "audio_norms": {
                "dialogue_avg_db": dlg_db,
                "music_avg_db": mus_db,
                "dialogue_vs_music_offset_db": db_offset,
            },
        }

    @staticmethod
    def parse_edit_notes(edit_notes_path: Path, max_rules: int = 10) -> dict[str, Any]:
        """Parse EDIT-NOTES.md into concise rules and structured profile overrides."""
        if not edit_notes_path.exists():
            return {"rules": [], "overrides": {}}

        rules: list[str] = []
        overrides: dict[str, Any] = {}
        seen_norm: set[str] = set()

        for raw in edit_notes_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or line.startswith("|") or line.startswith("---"):
                continue
            cleaned = re.sub(r"^(?:[-*]|\d+[.)])\s+", "", line).strip()
            cleaned = re.sub(r"\s+", " ", cleaned)

            # Extract structured key-value hints
            m_font = re.search(r"\b(?:primary\s+)?font\s*[:=]\s*([A-Za-z0-9 _-]+)", cleaned, re.I)
            if m_font:
                overrides["primary_font"] = m_font.group(1).strip()

            m_drx = re.search(r"([A-Za-z0-9._-]+\.drx)\b", cleaned, re.I)
            if m_drx:
                overrides["default_drx"] = m_drx.group(1).strip()

            m_cut = re.search(r"\b(?:avg[_\s]?cut|cut\s+length)\s*[:=]\s*([0-9]+(?:\.[0-9]+)?)\s*s?\b", cleaned, re.I)
            if m_cut:
                overrides["avg_cut_sec"] = float(m_cut.group(1))

            m_lufs = re.search(r"\b(?:target[_\s]?lufs|loudness)\s*[:=]\s*(-?[0-9]+(?:\.[0-9]+)?)\b", cleaned, re.I)
            if m_lufs:
                overrides["target_lufs"] = float(m_lufs.group(1))

            m_bed = re.search(r"\b(?:music[_\s]?bed|bgm)\s*[:=]\s*(-?[0-9]+(?:\.[0-9]+)?)\s*db\b", cleaned, re.I)
            if m_bed:
                overrides["music_bed_db"] = float(m_bed.group(1))

            m_lang = re.search(r"\b(?:subtitle[_\s]?language|language)\s*[:=]\s*(Arabic|Darija|French|English)\b", cleaned, re.I)
            if m_lang:
                overrides["subtitle_language"] = m_lang.group(1).capitalize()

            if 12 <= len(cleaned) <= 180:
                norm = cleaned.lower()
                if norm not in seen_norm:
                    seen_norm.add(norm)
                    rules.append(cleaned)
            if len(rules) >= max_rules:
                break

        return {"rules": rules, "overrides": overrides}

    @classmethod
    def _extract_edit_notes_rules(cls, edit_notes_path: Path, max_rules: int = 4) -> list[str]:
        return cls.parse_edit_notes(edit_notes_path, max_rules=max_rules)["rules"]

    def _load_history(self, cid: str) -> list[dict[str, Any]]:
        hp = self.clients_dir / cid / "history.json"
        if not hp.exists():
            return []
        try:
            data = json.loads(hp.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save_history(self, cid: str, history: list[dict[str, Any]]) -> None:
        hp = self.clients_dir / cid / "history.json"
        hp.write_text(json.dumps(history[-MAX_HISTORY_SAMPLES:], indent=2, ensure_ascii=False), encoding="utf-8")

    def merge_into_profile(
        self,
        client_id: str,
        metrics: dict[str, Any],
        edit_notes_path: Path | None = None,
    ) -> dict[str, Any]:
        """Merge extracted timeline metrics into history (median + confidence) & EDIT-NOTES.md."""
        cid = _slug(client_id)
        cdir = self.clients_dir / cid
        pf = cdir / "profile.json"
        profile = self.get_profile(cid) if pf.exists() else self.create_profile(cid)

        history = self._load_history(cid)
        pacing_m = metrics.get("pacing", {})
        tl_layout = metrics.get("track_layout", {})
        grade_m = metrics.get("grade_and_fusion", {})
        audio_m = metrics.get("audio_norms", {})

        sample = {
            "timeline": metrics.get("timeline"),
            "analyzed_at": metrics.get("analyzed_at"),
            "avg_cut_sec": float(pacing_m.get("avg_cut_sec") or 0.0),
            "cuts_per_minute": float(pacing_m.get("cuts_per_minute") or 0.0),
            "avg_color_nodes": float(grade_m.get("avg_color_nodes") or 0.0),
            "fusion_comp_clips": int(grade_m.get("fusion_comp_clips") or 0),
            "audio_offset_db": float(audio_m.get("dialogue_vs_music_offset_db") or 18.0),
        }
        history.append(sample)
        self._save_history(cid, history)

        cut_vals = [h["avg_cut_sec"] for h in history if h.get("avg_cut_sec", 0) > 0]
        cpm_vals = [h["cuts_per_minute"] for h in history if h.get("cuts_per_minute", 0) > 0]
        node_vals = [h["avg_color_nodes"] for h in history]
        offset_vals = [h["audio_offset_db"] for h in history]

        med_cut = _median(cut_vals)
        med_cpm = _median(cpm_vals)
        confidence = _compute_confidence(cut_vals)

        pr = profile.setdefault("pacing_rules", {})
        if med_cut > 0:
            pr["avg_cut_sec"] = med_cut
            pr["cuts_per_minute"] = med_cpm
            pr["preset"] = "fast_reel" if med_cut <= 2.4 else ("balanced" if med_cut <= 3.8 else "cinematic")
        if tl_layout.get("sfx_intensity"):
            pr["sfx_intensity"] = tl_layout["sfx_intensity"]

        profile["target_aspect_ratio"] = metrics.get("aspect_ratio", profile.get("target_aspect_ratio", "9:16"))
        if profile["target_aspect_ratio"] == "9:16":
            profile["platform"] = "instagram_reel"
            profile["render_preset"] = "reel_1080x1920_h264"
        else:
            profile.setdefault("platform", "youtube_16_9")
            profile.setdefault("render_preset", "youtube_1920x1080_h264")

        stats = profile.setdefault("learned_stats", {})
        stats["samples_analyzed"] = len(history)
        stats["last_timeline"] = metrics.get("timeline")
        stats["last_analyzed_at"] = metrics.get("analyzed_at")
        stats["median_cut_sec"] = med_cut
        stats["iqr_cut_sec"] = _iqr(cut_vals)
        stats["avg_color_nodes"] = _median(node_vals)
        stats["fusion_comp_clips"] = sample["fusion_comp_clips"]
        stats["audio_offset_db"] = _median(offset_vals)
        stats["confidence"] = confidence
        stats["track_layout"] = {
            "video": tl_layout.get("video_tracks", 1),
            "audio": tl_layout.get("audio_tracks", 1),
            "subtitles": tl_layout.get("subtitle_tracks", 0),
        }

        notes_candidate = edit_notes_path or (cdir / "EDIT-NOTES.md")
        prefs: list[str] = list(profile.get("learned_preferences") or [])
        if notes_candidate and notes_candidate.exists():
            parsed = self.parse_edit_notes(notes_candidate, max_rules=10)
            for r in parsed["rules"]:
                if r not in prefs:
                    prefs.append(r)
            ov = parsed["overrides"]
            if "primary_font" in ov:
                profile["primary_font"] = ov["primary_font"]
            if "default_drx" in ov:
                profile["default_drx"] = ov["default_drx"]
            if "subtitle_language" in ov:
                profile["subtitle_language"] = ov["subtitle_language"]
            if "avg_cut_sec" in ov:
                pr["avg_cut_sec"] = ov["avg_cut_sec"]
            if "target_lufs" in ov or "music_bed_db" in ov:
                audio_norms = profile.setdefault("audio_norms", {})
                if "target_lufs" in ov:
                    audio_norms["target_lufs"] = ov["target_lufs"]
                if "music_bed_db" in ov:
                    audio_norms["music_bed_db"] = ov["music_bed_db"]

        profile["learned_preferences"] = prefs[:12]

        pf.write_text(json.dumps(profile, indent=2, ensure_ascii=False), encoding="utf-8")
        return profile

    @staticmethod
    def score_media_heuristics(media_path: Path, enable_heuristics: bool = False) -> dict[str, Any]:
        """Optional local audio-activity + OpenCV sharpness heuristics behind an explicit flag."""
        if not enable_heuristics:
            return {
                "enabled": False,
                "route": "disabled",
                "reason": "Pass enable_heuristics=True to run local audio-activity / OpenCV sharpness scoring.",
            }
        if not media_path.exists():
            raise FileNotFoundError(f"Media file not found: {media_path}")

        silences = BeatDetector.detect_silences(media_path, noise_db=-35.0, min_duration_s=0.35)
        silence_sec = sum(float(s.get("duration", 0.0)) for s in silences)

        visual_score: float | None = None
        backend = "ffmpeg_audio_activity"
        if media_path.suffix.lower() in {".mp4", ".mov", ".mkv", ".avi", ".mxf", ".webm"}:
            try:
                import cv2  # type: ignore

                cap = cv2.VideoCapture(str(media_path))
                if cap.isOpened():
                    ok, frame = cap.read()
                    cap.release()
                    if ok and frame is not None:
                        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                        lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
                        visual_score = round(min(1.0, lap_var / 500.0), 3)
                        backend = "opencv_sharpness+ffmpeg_audio"
            except Exception:
                pass

        return {
            "enabled": True,
            "route": "local_media_heuristics",
            "backend": backend,
            "media_path": str(media_path),
            "silence_segments": len(silences),
            "total_silence_sec": round(silence_sec, 2),
            "visual_sharpness_score": visual_score,
        }

    # ── Phase 6: Explicit Human Feedback Learning & Provenance ──

    def _feedback_log_path(self, cid: str) -> Path:
        return self.clients_dir / cid / "feedback_log.jsonl"

    def list_feedback(
        self,
        client_id: str,
        *,
        category: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Retrieve past explicit approval/rejection/correction records for a client."""
        cid = _slug(client_id)
        fp = self._feedback_log_path(cid)
        if not fp.is_file():
            return []
        entries: list[dict[str, Any]] = []
        for line in fp.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if category and str(rec.get("category") or "").lower() != category.lower():
                continue
            entries.append(rec)
        return entries[-max(1, int(limit)) :]

    def record_feedback(
        self,
        client_id: str,
        *,
        decision_type: str,
        category: str,
        preference_key: str,
        preference_value: Any,
        note: str = "",
        project_name: str = "",
        min_confirmations: int = 2,
    ) -> dict[str, Any]:
        """Record an explicit human approval/rejection/correction.

        Never promotes a permanent preference from a single ambiguous correction:
        requires `confirmations >= min_confirmations` before updating client profile preferences.
        """
        if decision_type not in ("approval", "rejection", "correction"):
            raise ValueError("decision_type must be 'approval', 'rejection', or 'correction'.")

        cid = _slug(client_id)
        pf = self.clients_dir / cid / "profile.json"
        profile = self.get_profile(cid) if pf.exists() else self.create_profile(cid)

        entry = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "decision_type": decision_type,
            "category": category.strip().lower(),
            "preference_key": preference_key.strip(),
            "preference_value": preference_value,
            "note": note.strip(),
            "project_name": project_name.strip(),
        }
        fp = self._feedback_log_path(cid)
        fp.parent.mkdir(parents=True, exist_ok=True)
        with fp.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

        # Count consistent non-rejection confirmations for this (key, value)
        all_fb = self.list_feedback(cid, limit=500)
        confirmations = sum(
            1
            for r in all_fb
            if r.get("preference_key") == entry["preference_key"]
            and r.get("preference_value") == entry["preference_value"]
            and r.get("decision_type") in ("approval", "correction")
        )
        rejections = sum(
            1
            for r in all_fb
            if r.get("preference_key") == entry["preference_key"]
            and r.get("preference_value") == entry["preference_value"]
            and r.get("decision_type") == "rejection"
        )

        promoted = False
        net_confirmations = confirmations - rejections
        if net_confirmations >= max(2, int(min_confirmations)):
            structured = profile.setdefault("learned_preferences_structured", {})
            conf_score = round(min(1.0, 1.0 - math.exp(-net_confirmations / 3.0)), 2)
            structured[entry["preference_key"]] = {
                "value": entry["preference_value"],
                "category": entry["category"],
                "confirmations": net_confirmations,
                "confidence": conf_score,
                "last_updated": entry["timestamp"],
                "provenance": f"explicit_human_{decision_type} ({net_confirmations} confirmations)",
            }
            pf.write_text(json.dumps(profile, indent=2, ensure_ascii=False), encoding="utf-8")
            promoted = True

        return {
            "recorded": True,
            "promoted": promoted,
            "confirmations": net_confirmations,
            "min_confirmations": max(2, int(min_confirmations)),
            "entry": entry,
        }

    def update_learned_preferences(
        self,
        client_id: str,
        *,
        preferences: list[str] | None = None,
        structured_preferences: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Allow users to inspect and explicitly edit or remove learned client preferences."""
        cid = _slug(client_id)
        pf = self.clients_dir / cid / "profile.json"
        profile = self.get_profile(cid)
        if preferences is not None:
            profile["learned_preferences"] = [str(p).strip() for p in preferences if str(p).strip()]
        if structured_preferences is not None:
            profile["learned_preferences_structured"] = dict(structured_preferences)
        pf.write_text(json.dumps(profile, indent=2, ensure_ascii=False), encoding="utf-8")
        return profile

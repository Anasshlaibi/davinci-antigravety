"""0-Token Edit Style Learner: extracts editing DNA from a finished Resolve timeline
and merges metrics + concise EDIT-NOTES.md rules into clients/<client-id>/profile.json.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from .resolve_bridge import ResolveBridge


ROOT_DIR = Path(__file__).resolve().parent.parent
CLIENTS_DIR = ROOT_DIR / "clients"


def _slug(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip()).strip("-").lower()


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
            "learned_stats": {"samples_analyzed": 0},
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
    def _extract_edit_notes_rules(edit_notes_path: Path, max_rules: int = 4) -> list[str]:
        if not edit_notes_path.exists():
            return []
        rules: list[str] = []
        for raw in edit_notes_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or line.startswith("|") or line.startswith("---"):
                continue
            cleaned = line.lstrip("-* ").strip()
            if 15 <= len(cleaned) <= 160:
                rules.append(cleaned)
            if len(rules) >= max_rules:
                break
        return rules

    def merge_into_profile(
        self,
        client_id: str,
        metrics: dict[str, Any],
        edit_notes_path: Path | None = None,
    ) -> dict[str, Any]:
        """Merge extracted timeline metrics + optional EDIT-NOTES.md into clients/<id>/profile.json."""
        cid = _slug(client_id)
        pf = self.clients_dir / cid / "profile.json"
        profile = self.get_profile(cid) if pf.exists() else self.create_profile(cid)

        stats = profile.setdefault("learned_stats", {})
        n = int(stats.get("samples_analyzed", 0))
        alpha = 1.0 if n == 0 else 0.35

        def ema(old: float | None, new: float) -> float:
            if old is None or n == 0:
                return round(new, 2)
            return round((1.0 - alpha) * float(old) + alpha * float(new), 2)

        pacing_m = metrics.get("pacing", {})
        pr = profile.setdefault("pacing_rules", {})
        if pacing_m.get("avg_cut_sec"):
            pr["avg_cut_sec"] = ema(pr.get("avg_cut_sec"), pacing_m["avg_cut_sec"])
            pr["cuts_per_minute"] = ema(pr.get("cuts_per_minute"), pacing_m.get("cuts_per_minute", 0.0))
            pr["preset"] = pacing_m.get("preset", pr.get("preset", "fast_reel"))

        tl_layout = metrics.get("track_layout", {})
        if tl_layout.get("sfx_intensity"):
            pr["sfx_intensity"] = tl_layout["sfx_intensity"]

        profile["target_aspect_ratio"] = metrics.get("aspect_ratio", profile.get("target_aspect_ratio", "9:16"))
        if profile["target_aspect_ratio"] == "9:16":
            profile["platform"] = "instagram_reel"
            profile["render_preset"] = "reel_1080x1920_h264"
        else:
            profile.setdefault("platform", "youtube_16_9")
            profile.setdefault("render_preset", "youtube_1920x1080_h264")

        stats["samples_analyzed"] = n + 1
        stats["last_timeline"] = metrics.get("timeline")
        stats["last_analyzed_at"] = metrics.get("analyzed_at")
        stats["avg_color_nodes"] = metrics.get("grade_and_fusion", {}).get("avg_color_nodes", 0.0)
        stats["fusion_comp_clips"] = metrics.get("grade_and_fusion", {}).get("fusion_comp_clips", 0)
        stats["audio_offset_db"] = metrics.get("audio_norms", {}).get("dialogue_vs_music_offset_db", 18.0)
        stats["track_layout"] = {
            "video": tl_layout.get("video_tracks", 1),
            "audio": tl_layout.get("audio_tracks", 1),
            "subtitles": tl_layout.get("subtitle_tracks", 0),
        }

        prefs: list[str] = list(profile.get("learned_preferences") or [])
        if edit_notes_path:
            for r in self._extract_edit_notes_rules(edit_notes_path):
                if r not in prefs:
                    prefs.append(r)
        profile["learned_preferences"] = prefs[:8]

        pf.write_text(json.dumps(profile, indent=2, ensure_ascii=False), encoding="utf-8")
        return profile

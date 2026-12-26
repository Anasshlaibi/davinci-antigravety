"""Reusable .drx PowerGrade application and Resolve render queue manager."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .path_safety import ensure_within_dir
from .resolve_bridge import ResolveBridge

TEMPLATES_DRX_DIR = Path(__file__).resolve().parent.parent / "templates" / "drx"

RENDER_PRESETS: dict[str, dict[str, Any]] = {
    "reel_1080x1920_h264": {
        "label": "Instagram / TikTok Reel (1080x1920 H.264 MP4)",
        "format": "mp4",
        "codec": "H264",
        "width": 1080,
        "height": 1920,
        "fps": 50.0,
    },
    "youtube_1920x1080_h264": {
        "label": "YouTube HD (1920x1080 H.264 MP4)",
        "format": "mp4",
        "codec": "H264",
        "width": 1920,
        "height": 1080,
        "fps": 24.0,
    },
    "master_4k_h265": {
        "label": "Master 4K UHD (2160x3840 / 3840x2160 H.265)",
        "format": "mp4",
        "codec": "H265",
        "width": 2160,
        "height": 3840,
        "fps": 50.0,
    },
}


class GradeAndRenderEngine:
    """Applies .drx PowerGrades safely and queues DaVinci Resolve renders."""

    def __init__(self, drx_dir: Path = TEMPLATES_DRX_DIR) -> None:
        self.drx_dir = drx_dir

    def list_drx_grades(self) -> list[dict[str, str]]:
        if not self.drx_dir.exists():
            return []
        return [
            {"name": p.name, "path": str(p)}
            for p in sorted(self.drx_dir.glob("*.drx"), key=lambda x: x.name.lower())
        ]

    def apply_drx_grade(
        self,
        bridge: ResolveBridge,
        drx_name: str,
        track_index: int = 1,
        item_indices: list[int] | None = None,
        backup_version: bool = True,
    ) -> dict[str, Any]:
        """Apply a .drx PowerGrade to selected clips on a track, preserving an ungraded version."""
        drx_path = ensure_within_dir(self.drx_dir, drx_name)
        if not drx_path.exists():
            raise FileNotFoundError(f"DRX PowerGrade not found: {drx_path}")

        def _do() -> dict[str, Any]:
            pm, proj, tl = bridge.get_project_and_timeline()
            if not tl:
                raise RuntimeError("No active timeline.")

            if hasattr(bridge.resolve, "OpenPage"):
                bridge.resolve.OpenPage("color")
            items = tl.GetItemListInTrack("video", track_index) or []
            if not items:
                raise RuntimeError(f"No video items on V{track_index}.")

            targets = [items[i] for i in item_indices if 0 <= i < len(items)] if item_indices else items
            applied: list[dict[str, Any]] = []

            # Apply DRX to the first clip, then use CopyGrades() for remaining clips when supported
            # (avoids Resolve 20.x N-RAW IPC stalls caused by repeated ApplyGradeFromDRX calls).
            first_graded_item = None
            for idx, it in enumerate(targets):
                if backup_version and callable(getattr(it, "GetVersionNameList", None)):
                    existing = it.GetVersionNameList(0) or []
                    if "00_Ungraded_Backup" not in existing and callable(getattr(it, "AddVersion", None)):
                        it.AddVersion("00_Ungraded_Backup", 0)
                    ver_name = f"01_{drx_path.stem[:28]}"
                    if ver_name not in (it.GetVersionNameList(0) or []) and callable(getattr(it, "AddVersion", None)):
                        it.AddVersion(ver_name, 0)
                    if callable(getattr(it, "LoadVersionByName", None)):
                        it.LoadVersionByName(ver_name, 0)

                if idx == 0:
                    if not callable(getattr(it, "GetNodeGraph", None)):
                        continue
                    ng = it.GetNodeGraph()
                    if not ng:
                        continue
                    if callable(getattr(ng, "ResetAllGrades", None)):
                        ng.ResetAllGrades()
                    ok = bool(ng.ApplyGradeFromDRX(str(drx_path), 0))
                    applied.append({"clip": it.GetName(), "applied": ok, "nodes": ng.GetNumNodes()})
                    if ok:
                        first_graded_item = it
                elif first_graded_item is not None and callable(getattr(first_graded_item, "CopyGrades", None)):
                    ok = bool(first_graded_item.CopyGrades([it]))
                    applied.append({"clip": it.GetName(), "applied": ok, "copied_from": first_graded_item.GetName()})
                else:
                    if not callable(getattr(it, "GetNodeGraph", None)):
                        continue
                    ng = it.GetNodeGraph()
                    if not ng:
                        continue
                    if callable(getattr(ng, "ResetAllGrades", None)):
                        ng.ResetAllGrades()
                    ok = bool(ng.ApplyGradeFromDRX(str(drx_path), 0))
                    applied.append({"clip": it.GetName(), "applied": ok, "nodes": ng.GetNumNodes()})

            bridge.resolve.OpenPage("edit")
            pm.SaveProject()
            bridge.invalidate_cache()
            return {"success": True, "drx": drx_name, "clips_graded": len(applied), "details": applied}

        return bridge.run_locked(_do)

    def queue_render(
        self,
        bridge: ResolveBridge,
        output_dir: Path,
        custom_name: str,
        preset_key: str = "reel_1080x1920_h264",
        start_render: bool = False,
    ) -> dict[str, Any]:
        """Add (and optionally start) a render job for the active timeline."""
        def _do() -> dict[str, Any]:
            pm, proj, tl = bridge.get_project_and_timeline()
            if not tl:
                raise RuntimeError("No active timeline to render.")
            if proj.IsRenderingInProgress():
                raise RuntimeError("A render job is already in progress.")

            preset = RENDER_PRESETS.get(preset_key, RENDER_PRESETS["reel_1080x1920_h264"])
            output_dir.mkdir(parents=True, exist_ok=True)

            proj.SetCurrentRenderMode(1)
            proj.SetCurrentRenderFormatAndCodec(preset["format"], preset["codec"])
            settings = {
                "TargetDir": str(output_dir.resolve()),
                "CustomName": custom_name,
                "SelectAllFrames": False,
                "MarkIn": int(tl.GetStartFrame()),
                "MarkOut": int(tl.GetEndFrame()) - 1,
                "FormatWidth": int(tl.GetSetting("timelineResolutionWidth") or preset["width"]),
                "FormatHeight": int(tl.GetSetting("timelineResolutionHeight") or preset["height"]),
                "FrameRate": float(tl.GetSetting("timelineFrameRate") or preset["fps"]),
                "ExportVideo": True,
                "ExportAudio": True,
            }
            if not proj.SetRenderSettings(settings):
                raise RuntimeError("SetRenderSettings returned False.")

            job_id = proj.AddRenderJob()
            if not job_id:
                raise RuntimeError("AddRenderJob failed.")

            started = False
            if start_render:
                started = bool(proj.StartRendering(job_id))

            pm.SaveProject()
            return {
                "success": True,
                "job_id": job_id,
                "started": started,
                "output_dir": str(output_dir.resolve()),
                "custom_name": custom_name,
                "preset": preset_key,
            }

        return bridge.run_locked(_do)

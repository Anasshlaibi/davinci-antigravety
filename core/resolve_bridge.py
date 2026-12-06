"""DaVinci Resolve live connection, state inspection, and automatic timeline backup."""

from __future__ import annotations

import os
import sys
from datetime import datetime
from typing import Any


RESOLVE_SCRIPT_LIB = r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
RESOLVE_MODULES_DIR = r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules"
RESOLVE_APP_DIR = r"C:\Program Files\Blackmagic Design\DaVinci Resolve"


class ResolveBridge:
    """Thin, safe wrapper around DaVinciResolveScript with automatic backup helpers."""

    def __init__(self) -> None:
        self._resolve = None

    def connect(self) -> Any | None:
        """Connect to a running DaVinci Resolve instance, or return None if offline."""
        os.environ.setdefault("RESOLVE_SCRIPT_LIB", RESOLVE_SCRIPT_LIB)
        os.environ.setdefault("PYTHONHOME", sys.base_prefix)
        if os.path.isdir(RESOLVE_APP_DIR) and hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(RESOLVE_APP_DIR)
            except OSError:
                pass
        if RESOLVE_MODULES_DIR not in sys.path:
            sys.path.insert(0, RESOLVE_MODULES_DIR)

        try:
            import DaVinciResolveScript as dvr  # type: ignore

            self._resolve = dvr.scriptapp("Resolve")
        except Exception:
            self._resolve = None
        return self._resolve

    @property
    def resolve(self) -> Any | None:
        return self._resolve or self.connect()

    def get_project_and_timeline(self) -> tuple[Any, Any, Any]:
        """Return (project_manager, project, timeline). Raises RuntimeError if unavailable."""
        r = self.resolve
        if not r:
            raise RuntimeError("DaVinci Resolve is not running or scripting is disabled.")
        pm = r.GetProjectManager()
        proj = pm.GetCurrentProject()
        if not proj:
            raise RuntimeError("No active DaVinci Resolve project is open.")
        tl = proj.GetCurrentTimeline()
        return pm, proj, tl

    def list_bins(self, proj: Any) -> list[dict[str, Any]]:
        """Return Media Pool folders with clip counts."""
        mp = proj.GetMediaPool()
        root = mp.GetRootFolder()
        bins = [{"name": root.GetName(), "clip_count": len(root.GetClipList() or []), "is_root": True}]
        for sub in root.GetSubFolderList() or []:
            bins.append({
                "name": sub.GetName(),
                "clip_count": len(sub.GetClipList() or []),
                "is_root": False,
            })
        return bins

    def get_live_state(self) -> dict[str, Any]:
        """Return a compact JSON summary of Resolve's live project, timeline, and bins."""
        r = self.resolve
        if not r:
            return {
                "connected": False,
                "page": None,
                "project": None,
                "timeline": None,
                "bins": [],
                "message": "DaVinci Resolve is offline (UI running in standalone planning mode).",
            }

        pm = r.GetProjectManager()
        proj = pm.GetCurrentProject()
        if not proj:
            return {
                "connected": True,
                "page": r.GetCurrentPage(),
                "project": None,
                "timeline": None,
                "bins": [],
            }

        tl = proj.GetCurrentTimeline()
        tl_info = None
        if tl:
            fps = float(tl.GetSetting("timelineFrameRate") or 24.0)
            st = int(tl.GetStartFrame() or 0)
            en = int(tl.GetEndFrame() or 0)
            v_tracks = int(tl.GetTrackCount("video") or 0)
            a_tracks = int(tl.GetTrackCount("audio") or 0)
            s_tracks = int(tl.GetTrackCount("subtitle") or 0)
            v1_items = tl.GetItemListInTrack("video", 1) or []
            tl_info = {
                "name": tl.GetName(),
                "id": tl.GetUniqueId(),
                "width": int(tl.GetSetting("timelineResolutionWidth") or 1920),
                "height": int(tl.GetSetting("timelineResolutionHeight") or 1080),
                "fps": fps,
                "duration_seconds": round(max(0, en - st) / fps, 2) if fps else 0.0,
                "timecode": tl.GetCurrentTimecode(),
                "tracks": {"video": v_tracks, "audio": a_tracks, "subtitle": s_tracks},
                "v1_clip_count": len(v1_items),
            }

        return {
            "connected": True,
            "page": r.GetCurrentPage(),
            "project": proj.GetName(),
            "timeline": tl_info,
            "bins": self.list_bins(proj),
        }

    def backup_active_timeline(self, prefix: str = "Timeline_AI_Backup") -> dict[str, Any]:
        """Duplicate the active timeline before edits, keeping the original untouched."""
        pm, proj, tl = self.get_project_and_timeline()
        if not tl:
            raise RuntimeError("No active timeline to back up.")

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{prefix}_{stamp}"
        dup = tl.DuplicateTimeline(backup_name)
        if not dup:
            raise RuntimeError(f"Failed to duplicate timeline '{tl.GetName()}' as '{backup_name}'.")

        # Keep the user's original timeline active so backup stays safe
        proj.SetCurrentTimeline(tl)
        pm.SaveProject()
        return {
            "success": True,
            "original_timeline": tl.GetName(),
            "backup_timeline": dup.GetName(),
            "backup_id": dup.GetUniqueId(),
        }

    def save_project(self) -> bool:
        pm, _, _ = self.get_project_and_timeline()
        return bool(pm.SaveProject())

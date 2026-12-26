"""Cross-platform DaVinci Resolve live connection, lock serialization, state cache, and backup."""

from __future__ import annotations

import os
import platform
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, TypeVar

T = TypeVar("T")


def _candidate_resolve_paths() -> dict[str, list[str]]:
    """Build ordered candidate paths from environment variables + OS-specific defaults."""
    system = platform.system()
    libs: list[str] = []
    modules: list[str] = []
    app_dirs: list[str] = []

    if os.environ.get("RESOLVE_SCRIPT_LIB"):
        libs.append(os.environ["RESOLVE_SCRIPT_LIB"])
    if os.environ.get("RESOLVE_MODULES_DIR"):
        modules.append(os.environ["RESOLVE_MODULES_DIR"])
    if os.environ.get("RESOLVE_SCRIPT_API"):
        api_root = Path(os.environ["RESOLVE_SCRIPT_API"])
        modules.append(str(api_root / "Modules"))

    if system == "Windows":
        prog_files = os.environ.get("ProgramFiles", r"C:\Program Files")
        prog_data = os.environ.get("ProgramData", r"C:\ProgramData")
        app_dir = str(Path(prog_files) / "Blackmagic Design" / "DaVinci Resolve")
        app_dirs.append(app_dir)
        libs.append(str(Path(app_dir) / "fusionscript.dll"))
        modules.append(str(Path(prog_data) / "Blackmagic Design" / "DaVinci Resolve" / "Support" / "Developer" / "Scripting" / "Modules"))
    elif system == "Darwin":
        app_dir = "/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion"
        app_dirs.append(app_dir)
        libs.append(str(Path(app_dir) / "fusionscript.so"))
        modules.append("/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules")
    else:  # Linux
        app_dir = "/opt/resolve/libs/Fusion"
        app_dirs.append(app_dir)
        libs.append(str(Path(app_dir) / "fusionscript.so"))
        modules.append("/opt/resolve/Developer/Scripting/Modules")

    return {"libs": libs, "modules": modules, "app_dirs": app_dirs}


class ResolveBridge:
    """Thread-safe wrapper around DaVinciResolveScript with TTL state cache and timeline backup."""

    def __init__(self, state_cache_ttl: float = 1.5) -> None:
        self._resolve = None
        self._lock = threading.RLock()
        self._state_cache_ttl = state_cache_ttl
        self._cached_state: dict[str, Any] | None = None
        self._cached_at: float = 0.0
        self.last_connect_error: str | None = None

    def run_locked(self, fn: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        """Serialize every DaVinci Resolve API call through a single re-entrant lock."""
        with self._lock:
            return fn(*args, **kwargs)

    def invalidate_cache(self) -> None:
        self._cached_state = None
        self._cached_at = 0.0

    def connect(self) -> Any | None:
        """Connect to a running DaVinci Resolve instance using env vars + OS defaults."""
        with self._lock:
            cands = _candidate_resolve_paths()
            tried: list[str] = []

            os.environ.setdefault("PYTHONHOME", sys.base_prefix)
            for app_dir in cands["app_dirs"]:
                if os.path.isdir(app_dir) and hasattr(os, "add_dll_directory"):
                    try:
                        os.add_dll_directory(app_dir)
                    except OSError:
                        pass

            chosen_lib = None
            for lib_path in cands["libs"]:
                tried.append(lib_path)
                if os.path.exists(lib_path):
                    chosen_lib = lib_path
                    os.environ.setdefault("RESOLVE_SCRIPT_LIB", lib_path)
                    break

            chosen_mod = None
            for mod_dir in cands["modules"]:
                tried.append(mod_dir)
                if os.path.isdir(mod_dir):
                    chosen_mod = mod_dir
                    if mod_dir not in sys.path:
                        sys.path.insert(0, mod_dir)
                    break

            if not chosen_mod:
                self.last_connect_error = f"Resolve Scripting Modules directory not found. Paths tried: {tried}"
                self._resolve = None
                return None

            try:
                import DaVinciResolveScript as dvr  # type: ignore

                self._resolve = dvr.scriptapp("Resolve")
                if not self._resolve:
                    self.last_connect_error = (
                        f"DaVinci Resolve is not running or external scripting is disabled "
                        f"(lib={chosen_lib or 'none'}, modules={chosen_mod})."
                    )
                else:
                    self.last_connect_error = None
            except Exception as exc:
                self.last_connect_error = f"Failed to load DaVinciResolveScript ({exc}). Paths tried: {tried}"
                self._resolve = None
            return self._resolve

    @property
    def resolve(self) -> Any | None:
        return self._resolve or self.connect()

    def is_connected(self, attempt_connect: bool = False) -> bool:
        """Return True if a live Resolve handle is attached (optionally attempting connect)."""
        with self._lock:
            if self._resolve is not None:
                return True
            if attempt_connect:
                return self.connect() is not None
            return False

    def get_project_and_timeline(self) -> tuple[Any, Any, Any]:
        """Return (project_manager, project, timeline). Raises RuntimeError if unavailable."""
        r = self.resolve
        if not r:
            raise RuntimeError(self.last_connect_error or "DaVinci Resolve is not running.")
        pm = r.GetProjectManager()
        proj = pm.GetCurrentProject()
        if not proj:
            raise RuntimeError("No active DaVinci Resolve project is open.")
        tl = proj.GetCurrentTimeline()
        return pm, proj, tl

    def get_version_info(self) -> dict[str, Any]:
        """Return Resolve product/version info if connected, safely handling minimal mocks."""
        with self._lock:
            r = self._resolve
            if not r:
                return {"connected": False, "product": None, "version": None}
            prod = r.GetProductName() if hasattr(r, "GetProductName") else None
            ver = r.GetVersionString() if hasattr(r, "GetVersionString") else None
            return {
                "connected": True,
                "product": str(prod) if isinstance(prod, str) else None,
                "version": str(ver) if isinstance(ver, str) else None,
            }

    def list_bins(self, proj: Any) -> list[dict[str, Any]]:
        """Recursively return Media Pool folders with clip counts and folder paths."""
        mp = proj.GetMediaPool()
        root = mp.GetRootFolder()
        bins: list[dict[str, Any]] = []

        def _walk(folder: Any, prefix: str, is_root: bool) -> None:
            fname = folder.GetName()
            fpath = fname if not prefix else f"{prefix}/{fname}"
            bins.append({
                "name": fname,
                "path": fpath,
                "clip_count": len(folder.GetClipList() or []),
                "is_root": is_root,
            })
            for sub in folder.GetSubFolderList() or []:
                _walk(sub, fpath, False)

        _walk(root, "", True)
        return bins

    def get_live_state(self, force_refresh: bool = False) -> dict[str, Any]:
        """Return a cached (1.5s TTL) compact JSON summary of Resolve's live project, timeline, and bins."""
        with self._lock:
            now = time.monotonic()
            if (
                not force_refresh
                and self._cached_state is not None
                and (now - self._cached_at) < self._state_cache_ttl
            ):
                return self._cached_state

            state = self._fetch_live_state_unlocked()
            self._cached_state = state
            self._cached_at = now
            return state

    def _fetch_live_state_unlocked(self) -> dict[str, Any]:
        r = self.resolve
        if not r:
            return {
                "connected": False,
                "page": None,
                "project": None,
                "timeline": None,
                "bins": [],
                "message": self.last_connect_error or "DaVinci Resolve is offline.",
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
        def _do() -> dict[str, Any]:
            pm, proj, tl = self.get_project_and_timeline()
            if not tl:
                raise RuntimeError("No active timeline to back up.")

            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"{prefix}_{stamp}"
            dup = tl.DuplicateTimeline(backup_name)
            if not dup:
                raise RuntimeError(f"Failed to duplicate timeline '{tl.GetName()}' as '{backup_name}'.")

            proj.SetCurrentTimeline(tl)
            pm.SaveProject()
            self.invalidate_cache()
            return {
                "success": True,
                "original_timeline": tl.GetName(),
                "backup_timeline": dup.GetName(),
                "backup_id": dup.GetUniqueId(),
            }

        return self.run_locked(_do)

    def save_project(self) -> bool:
        def _do() -> bool:
            pm, _, _ = self.get_project_and_timeline()
            return bool(pm.SaveProject())

        return self.run_locked(_do)

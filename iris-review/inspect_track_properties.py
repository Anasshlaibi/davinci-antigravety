import os
import sys

_ri = r"C:\Program Files\Blackmagic Design\DaVinci Resolve"
os.environ["RESOLVE_SCRIPT_LIB"] = os.path.join(_ri, "fusionscript.dll")
sys.path.insert(0, r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
if not os.environ.get("PYTHONHOME"):
    os.environ["PYTHONHOME"] = sys.base_prefix
_cp = os.environ.get("PATH", "")
if _ri.lower() not in _cp.lower():
    os.environ["PATH"] = _ri + os.pathsep + _cp
if hasattr(os, "add_dll_directory"):
    try:
        os.add_dll_directory(_ri)
    except OSError:
        pass

import DaVinciResolveScript as dvr

def main():
    r = dvr.scriptapp("Resolve")
    p = r.GetProjectManager().GetCurrentProject()
    tl = p.GetCurrentTimeline()
    
    for v_idx in range(1, tl.GetTrackCount("video") + 1):
        items = tl.GetItemListInTrack("video", v_idx) or []
        print(f"\n--- TRACK V{v_idx} ---")
        for it in items:
            p_dict = it.GetProperty() or {}
            print(f"[{it.GetStart()}..{it.GetEnd()}] {it.GetName()}: ZoomX={p_dict.get('ZoomX')}, Opacity={p_dict.get('Opacity')}, CompositeMode={p_dict.get('CompositeMode')}")

if __name__ == "__main__":
    main()


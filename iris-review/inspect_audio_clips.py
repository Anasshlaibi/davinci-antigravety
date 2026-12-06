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
    
    # Check all clips in A1 and A2 between frame 180000 and 181600
    for t_idx in (1, 2):
        items = tl.GetItemListInTrack("audio", t_idx) or []
        print(f"\n--- AUDIO TRACK A{t_idx} ---")
        for it in items:
            if it.GetStart() < 182000:
                mpi = it.GetMediaPoolItem()
                fpath = mpi.GetClipProperty("File Path") if mpi else "N/A"
                print(f"[{it.GetStart()}..{it.GetEnd()}] {it.GetName()} | path: {fpath}")

if __name__ == "__main__":
    main()


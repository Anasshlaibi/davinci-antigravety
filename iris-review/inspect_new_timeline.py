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
    print("Project:", p.GetName())
    print("Timeline:", tl.GetName())
    print("FPS:", tl.GetSetting("timelineFrameRate"))
    print("Res:", tl.GetSetting("timelineResolutionWidth"), "x", tl.GetSetting("timelineResolutionHeight"))
    print("StartFrame:", tl.GetStartFrame())
    
    v_cnt = tl.GetTrackCount("video")
    a_cnt = tl.GetTrackCount("audio")
    print(f"Tracks: Video={v_cnt}, Audio={a_cnt}")
    
    print("\n--- VIDEO CLIPS ---")
    for t in range(1, v_cnt + 1):
        name = tl.GetTrackName("video", t)
        items = tl.GetItemListInTrack("video", t) or []
        print(f"Track V{t} ('{name}') - {len(items)} items:")
        for it in items:
            mpi = it.GetMediaPoolItem()
            fps = mpi.GetClipProperty("FPS") if mpi else "N/A"
            res = f"{mpi.GetClipProperty('Resolution')}" if mpi else "N/A"
            print(f"  [{it.GetStart()} -> {it.GetEnd()} | dur={it.GetDuration()}] {it.GetName()} (leftOff={it.GetLeftOffset()}, fps={fps}, res={res})")

    print("\n--- AUDIO CLIPS ---")
    for t in range(1, a_cnt + 1):
        name = tl.GetTrackName("audio", t)
        items = tl.GetItemListInTrack("audio", t) or []
        print(f"Track A{t} ('{name}') - {len(items)} items:")
        for it in items:
            print(f"  [{it.GetStart()} -> {it.GetEnd()} | dur={it.GetDuration()}] {it.GetName()} (leftOff={it.GetLeftOffset()})")

if __name__ == "__main__":
    main()


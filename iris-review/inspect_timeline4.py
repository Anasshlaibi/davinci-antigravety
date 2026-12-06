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
    print("Project:", p.GetName())
    print("All timelines in project:")
    for i in range(1, p.GetTimelineCount() + 1):
        tl = p.GetTimelineByIndex(i)
        print(f"  {i}. {tl.GetName()}")
        
    tl = p.GetCurrentTimeline()
    print(f"\n--- ACTIVE TIMELINE: {tl.GetName()} ---")
    base = tl.GetStartFrame()
    fps = float(tl.GetSetting("timelineFrameRate") or 50.0)
    w = tl.GetSetting("timelineResolutionWidth")
    h = tl.GetSetting("timelineResolutionHeight")
    print(f"Resolution: {w}x{h} | FPS: {fps} | StartFrame: {base}")
    
    v_cnt = tl.GetTrackCount("video")
    a_cnt = tl.GetTrackCount("audio")
    print(f"Tracks: Video={v_cnt}, Audio={a_cnt}")
    
    print("\n--- VIDEO TRACKS ---")
    for t in range(1, v_cnt + 1):
        name = tl.GetTrackName("video", t)
        items = tl.GetItemListInTrack("video", t) or []
        print(f"Track V{t} ('{name}') - {len(items)} items:")
        for it in items:
            mpi = it.GetMediaPoolItem()
            fps_c = mpi.GetClipProperty("FPS") if mpi else "N/A"
            dur_sec = it.GetDuration() / fps
            st_sec = (it.GetStart() - base) / fps
            print(f"  [{st_sec:05.2f}s -> {st_sec+dur_sec:05.2f}s | dur={it.GetDuration()}f ({dur_sec:04.2f}s)] {it.GetName()} (leftOff={it.GetLeftOffset()})")

    print("\n--- AUDIO TRACKS ---")
    for t in range(1, a_cnt + 1):
        name = tl.GetTrackName("audio", t)
        items = tl.GetItemListInTrack("audio", t) or []
        print(f"Track A{t} ('{name}') - {len(items)} items:")
        for it in items:
            dur_sec = it.GetDuration() / fps
            st_sec = (it.GetStart() - base) / fps
            print(f"  [{st_sec:05.2f}s -> {st_sec+dur_sec:05.2f}s | dur={it.GetDuration()}f ({dur_sec:04.2f}s)] {it.GetName()}")

if __name__ == "__main__":
    main()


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

def frames_to_tc(frame_num, fps=50):
    fps = int(round(fps))
    h = frame_num // (3600 * fps)
    rem = frame_num % (3600 * fps)
    m = rem // (60 * fps)
    rem = rem % (60 * fps)
    s = rem // fps
    f = rem % fps
    return f"{h:02d}:{m:02d}:{s:02d}:{f:02d}"

def main():
    r = dvr.scriptapp("Resolve")
    p = r.GetProjectManager().GetCurrentProject()
    tl = p.GetCurrentTimeline()
    base = tl.GetStartFrame()
    fps = float(tl.GetSetting("timelineFrameRate") or 50)
    
    out_dir = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_edit_stills"
    os.makedirs(out_dir, exist_ok=True)
    
    # Export stills across the 31 seconds of edit: every 2.5 seconds
    times = [0.5, 2.0, 4.0, 6.5, 9.0, 12.0, 15.0, 18.0, 21.0, 24.0, 27.0, 30.0]
    exported = []
    for t in times:
        fnum = base + int(round(t * fps))
        tc = frames_to_tc(fnum, fps)
        tl.SetCurrentTimecode(tc)
        sname = f"still_{t:04.1f}s.jpg"
        out_path = os.path.join(out_dir, sname)
        if os.path.exists(out_path):
            os.remove(out_path)
        ok = p.ExportCurrentFrameAsStill(out_path)
        print(f"Export @ {t:.1f}s ({tc}): ok={ok}")
        if ok and os.path.exists(out_path):
            exported.append(out_path)
            
    print(f"Exported {len(exported)} stills to {out_dir}")

if __name__ == "__main__":
    main()


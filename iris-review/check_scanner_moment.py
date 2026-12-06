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
    fps = 50.0
    
    out_dir = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_edit_stills\scanner_check"
    os.makedirs(out_dir, exist_ok=True)
    
    times = [10.5, 11.0, 11.5, 12.0, 12.5, 13.0]
    for t in times:
        fnum = base + int(round(t * fps))
        tc = frames_to_tc(fnum, fps)
        tl.SetCurrentTimecode(tc)
        out_path = os.path.join(out_dir, f"scan_{t:.1f}s.jpg")
        p.ExportCurrentFrameAsStill(out_path)
        print(f"Exported {out_path}")

if __name__ == "__main__":
    main()


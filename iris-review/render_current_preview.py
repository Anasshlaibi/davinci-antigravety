import os
import sys
import time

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
    
    out_dir = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_edit_stills"
    os.makedirs(out_dir, exist_ok=True)
    out_name = "town_edit_current"
    
    p.DeleteAllRenderJobs()
    
    # Render from 180000 to 181553 (the edited 31 seconds)
    p.SetRenderSettings({
        "SelectAllFrames": False,
        "MarkIn": 180000,
        "MarkOut": 181553,
        "TargetDir": out_dir,
        "CustomName": out_name,
        "ExportVideo": True,
        "ExportAudio": True,
        "FormatExtension": "mp4",
        "VideoCodec": "H264"
    })
    
    job_id = p.AddRenderJob()
    print("Added render job:", job_id)
    p.StartRendering(job_id)
    
    while p.IsRenderingInProgress():
        status = p.GetRenderJobStatus(job_id)
        pct = status.get("PercentageComplete", 0)
        print(f"Render progress: {pct}%")
        time.sleep(1)
        
    status = p.GetRenderJobStatus(job_id)
    print("Render finished with status:", status)
    
if __name__ == "__main__":
    main()


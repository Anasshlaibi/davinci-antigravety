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
    
    # Target timeline
    tl = None
    for i in range(1, p.GetTimelineCount() + 1):
        t = p.GetTimelineByIndex(i)
        if t.GetName() == "Timeline 1 - Master SFX & Polish":
            tl = t
            break
            
    if not tl:
        print("Timeline not found!")
        return
        
    p.SetCurrentTimeline(tl)
    
    out_dir = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_edit_stills"
    out_name = "town_edit_polished_sfx"
    
    # Remove existing mov if any
    target_mov = os.path.join(out_dir, out_name + ".mov")
    if os.path.exists(target_mov):
        try:
            os.remove(target_mov)
        except OSError:
            pass
            
    p.DeleteAllRenderJobs()
    p.SetRenderSettings({
        "SelectAllFrames": False,
        "MarkIn": 180000,
        "MarkOut": 181553,
        "TargetDir": out_dir,
        "CustomName": out_name,
        "ExportVideo": True,
        "ExportAudio": True,
        "FormatExtension": "mov",
        "VideoCodec": "H264"
    })
    
    job_id = p.AddRenderJob()
    p.StartRendering(job_id)
    print("Started render for:", out_name)
    
    while p.IsRenderingInProgress():
        status = p.GetRenderJobStatus(job_id)
        print(f"Render progress: {status.get('PercentageComplete', 0)}%")
        time.sleep(1)
        
    status = p.GetRenderJobStatus(job_id)
    print("Render complete:", status)

if __name__ == "__main__":
    main()


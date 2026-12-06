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
    
    out_dir = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\timeline4_stills"
    out_name = "tl4_audio_preview"
    
    p.DeleteAllRenderJobs()
    p.SetRenderSettings({
        "SelectAllFrames": False,
        "MarkIn": 180000,
        "MarkOut": 180000 + 1153, # 23.06s * 50 = 1153 frames
        "TargetDir": out_dir,
        "CustomName": out_name,
        "ExportVideo": False,
        "ExportAudio": True,
        "AudioCodec": "LinearPCM",
        "FormatExtension": "wav"
    })
    
    job_id = p.AddRenderJob()
    p.StartRendering(job_id)
    print("Exporting audio job:", job_id)
    
    import time
    while p.IsRenderingInProgress():
        time.sleep(0.5)
        
    print("Audio export finished:", p.GetRenderJobStatus(job_id))

if __name__ == "__main__":
    main()


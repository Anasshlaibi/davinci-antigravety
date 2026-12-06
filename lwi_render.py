import os,sys,time,json
from pathlib import Path
os.environ['RESOLVE_SCRIPT_LIB']=r'C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll'
sys.path.insert(0,r'C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules')
import DaVinciResolveScript as d
r=d.scriptapp('Resolve');pm=r.GetProjectManager();p=pm.GetCurrentProject();t=p.GetCurrentTimeline()
out=Path(__file__).parent/'lwi-revision'
name=sys.argv[1]
assert not p.IsRenderingInProgress()
assert p.SetCurrentRenderMode(1)
assert p.SetCurrentRenderFormatAndCodec('mp4','H264')
assert p.SetRenderSettings(dict(TargetDir=str(out),CustomName=name,SelectAllFrames=False,MarkIn=t.GetStartFrame(),MarkOut=t.GetEndFrame()-1,FormatWidth=1920,FormatHeight=1080,FrameRate=50,ExportVideo=True,ExportAudio=True))
job=p.AddRenderJob();assert job;assert p.StartRendering(job)
while p.IsRenderingInProgress():
 print(p.GetRenderJobStatus(job),flush=True);time.sleep(5)
status=p.GetRenderJobStatus(job);print(status,flush=True);assert status['JobStatus']=='Complete'
pm.SaveProject();r.OpenPage('edit')

import os,sys,time
from pathlib import Path
OUT=Path(__file__).parent/'smile-finish'
os.environ['RESOLVE_SCRIPT_LIB']=r'C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll'
sys.path.insert(0,r'C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules')
import DaVinciResolveScript as d
r=d.scriptapp('Resolve');pm=r.GetProjectManager();p=pm.GetCurrentProject();t=p.GetCurrentTimeline()
assert p.GetName()=='smile' and t.GetName()=='SMILE - Photo Impact Finish'
assert not p.IsRenderingInProgress();assert p.SetCurrentRenderMode(1);assert p.SetCurrentRenderFormatAndCodec('mp4','H264')
assert p.SetRenderSettings(dict(TargetDir=str(OUT),CustomName='SMILE-Photo-Impact',SelectAllFrames=False,MarkIn=t.GetStartFrame(),MarkOut=t.GetStartFrame()+358,FormatWidth=1440,FormatHeight=1080,FrameRate=25,ExportVideo=True,ExportAudio=True))
job=p.AddRenderJob();assert job;assert p.StartRendering(job)
while p.IsRenderingInProgress():
 print(p.GetRenderJobStatus(job),flush=True);time.sleep(3)
status=p.GetRenderJobStatus(job);print(status);assert status.get('JobStatus')=='Complete'
r.OpenPage('edit');pm.SaveProject()

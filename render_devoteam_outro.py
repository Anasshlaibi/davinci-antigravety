import os,sys,time
from pathlib import Path
OUT=Path(__file__).parent/'devoteam-intro'
os.environ['RESOLVE_SCRIPT_LIB']=r'C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll'
sys.path.insert(0,r'C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules')
import DaVinciResolveScript as d
r=d.scriptapp('Resolve');pm=r.GetProjectManager();p=pm.GetCurrentProject();t=p.GetCurrentTimeline()
assert t.GetName()=='Devoteam - Thank You Outro - 8s'
item=t.GetItemListInTrack('video',1)[0]
names=item.GetFusionCompNameList();print(names,flush=True)
assert item.LoadFusionCompByName(names[-1])
t.SetCurrentTimecode('01:00:03:00')
r.OpenPage('fusion');time.sleep(3);r.OpenPage('edit');pm.SaveProject()
assert not p.IsRenderingInProgress()
assert p.SetCurrentRenderMode(1);assert p.SetCurrentRenderFormatAndCodec('mp4','H264')
assert p.SetRenderSettings(dict(TargetDir=str(OUT),CustomName='Devoteam-Thank-You-Outro-final',SelectAllFrames=False,MarkIn=t.GetStartFrame(),MarkOut=t.GetStartFrame()+399,FormatWidth=1920,FormatHeight=1080,FrameRate=50,ExportVideo=True,ExportAudio=False))
job=p.AddRenderJob();assert job;assert p.StartRendering(job)
while p.IsRenderingInProgress():
    print(p.GetRenderJobStatus(job),flush=True);time.sleep(3)
status=p.GetRenderJobStatus(job);print(status);assert status.get('JobStatus')=='Complete'
r.OpenPage('edit');pm.SaveProject()

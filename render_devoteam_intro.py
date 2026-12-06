import os,sys,json,time
from pathlib import Path
OUT=Path(__file__).parent/'devoteam-intro'
os.environ['RESOLVE_SCRIPT_LIB']=r'C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll'
sys.path.insert(0,r'C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules')
import DaVinciResolveScript as d
r=d.scriptapp('Resolve'); pm=r.GetProjectManager(); p=pm.GetCurrentProject(); t=p.GetCurrentTimeline()
assert t.GetUniqueId()==json.loads((OUT/'intro.json').read_text())['timeline_id']
assert not p.IsRenderingInProgress()
assert p.SetCurrentRenderMode(1)
assert p.SetCurrentRenderFormatAndCodec('mp4','H264')
assert p.SetRenderSettings(dict(TargetDir=str(OUT),CustomName='Career-Managers-Morning-final',SelectAllFrames=False,MarkIn=t.GetStartFrame(),MarkOut=t.GetStartFrame()+249,FormatWidth=1920,FormatHeight=1080,FrameRate=50,ExportVideo=True,ExportAudio=False))
job=p.AddRenderJob(); assert job
(OUT/'render-job.json').write_text(json.dumps({'job':job}),encoding='utf-8')
assert p.StartRendering(job)
while p.IsRenderingInProgress():
    print(p.GetRenderJobStatus(job),flush=True); time.sleep(3)
status=p.GetRenderJobStatus(job); print(status,flush=True)
assert status.get('JobStatus')=='Complete',status
pm.SaveProject(); r.OpenPage('edit')

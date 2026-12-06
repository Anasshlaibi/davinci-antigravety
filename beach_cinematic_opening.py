exec(open('inspect_smile.py').read().split('report=')[0])
import time
assert p.GetName()=='Untitled Project 144' and t.GetName()=='Timeline 1'
out=Path('beach-vlog/cinematic').resolve();out.mkdir(exist_ok=True)
assert r.GetProjectManager().SaveProject();assert not p.IsRenderingInProgress()
assert p.SetCurrentRenderMode(1);assert p.SetCurrentRenderFormatAndCodec('mp4','H264')
assert p.SetRenderSettings(dict(TargetDir=str(out),CustomName='Your-Edited-Opening',SelectAllFrames=False,MarkIn=t.GetStartFrame(),MarkOut=t.GetStartFrame()+178,FormatWidth=1080,FormatHeight=1920,FrameRate=25,ExportVideo=True,ExportAudio=True))
job=p.AddRenderJob();assert job;assert p.StartRendering(job)
while p.IsRenderingInProgress():print(p.GetRenderJobStatus(job),flush=True);time.sleep(4)
status=p.GetRenderJobStatus(job);print(status,flush=True);assert status['JobStatus']=='Complete';r.OpenPage('edit')

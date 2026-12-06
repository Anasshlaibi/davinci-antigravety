exec(open('inspect_smile.py').read().split('report=')[0])
import time
assert p.GetName()=='photos' and t.GetName()=='Town Team - Working Copy - Before White Frame Update'
out=Path('photos-fashion/combustible').resolve()
assert not p.IsRenderingInProgress()
assert p.SetCurrentRenderMode(1);assert p.SetCurrentRenderFormatAndCodec('mp4','H264')
assert p.SetRenderSettings(dict(TargetDir=str(out),CustomName='Town-Team-Combustible-55s',SelectAllFrames=False,MarkIn=t.GetStartFrame(),MarkOut=t.GetStartFrame()+476,FormatWidth=1080,FormatHeight=1920,FrameRate=25,ExportVideo=True,ExportAudio=True))
job=p.AddRenderJob();assert job;assert p.StartRendering(job)
while p.IsRenderingInProgress():print(p.GetRenderJobStatus(job),flush=True);time.sleep(4)
status=p.GetRenderJobStatus(job);print(status,flush=True);assert status['JobStatus']=='Complete'
assert r.GetProjectManager().SaveProject();r.OpenPage('edit');t.SetCurrentTimecode('01:00:05:21')

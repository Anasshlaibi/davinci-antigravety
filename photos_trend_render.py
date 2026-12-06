exec(open('inspect_smile.py').read().split('report=')[0])
import time
assert p.GetName()=='photos' and t.GetName()=='Town Team - Left Right and White Flash - Trend'
assert not p.IsRenderingInProgress()
out=Path('photos-fashion/trend').resolve()
assert p.SetCurrentRenderMode(1);assert p.SetCurrentRenderFormatAndCodec('mp4','H264')
assert p.SetRenderSettings(dict(TargetDir=str(out),CustomName='Town-Team-Left-Right-Trend',SelectAllFrames=False,MarkIn=t.GetStartFrame(),MarkOut=t.GetEndFrame()-1,FormatWidth=1080,FormatHeight=1920,FrameRate=25,ExportVideo=True,ExportAudio=True))
job=p.AddRenderJob();assert job;assert p.StartRendering(job)
while p.IsRenderingInProgress():print(p.GetRenderJobStatus(job),flush=True);time.sleep(4)
status=p.GetRenderJobStatus(job);print(status,flush=True);assert status['JobStatus']=='Complete'
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')

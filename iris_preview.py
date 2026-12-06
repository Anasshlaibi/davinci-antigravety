import time
exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 151' and t.GetName()=='Iris - Black Friday - Animated'
out=Path('iris-review').resolve()
assert not p.IsRenderingInProgress()
assert p.SetCurrentRenderMode(1);assert p.SetCurrentRenderFormatAndCodec('mp4','H264')
assert p.SetRenderSettings(dict(TargetDir=str(out),CustomName='Iris-Black-Friday-Animated-Preview',SelectAllFrames=False,MarkIn=t.GetStartFrame(),MarkOut=t.GetEndFrame()-1,FormatWidth=1080,FormatHeight=1920,FrameRate=50,ExportVideo=True,ExportAudio=True))
job=p.AddRenderJob();assert job;assert p.StartRendering(job)
print('JOB',job,flush=True)
while p.IsRenderingInProgress():
 print(p.GetRenderJobStatus(job),flush=True);time.sleep(5)
print(p.GetRenderJobStatus(job),flush=True)
r.OpenPage('edit');r.GetProjectManager().SaveProject()

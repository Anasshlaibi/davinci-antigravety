exec(open('inspect_smile.py').read().split('report=')[0])
import time
assert p.GetName()=='Untitled Project 147' and t.GetName()=='Clothes - Grab Reveal Polish'
out=Path('clothes-grab').resolve()
assert not p.IsRenderingInProgress();assert p.SetCurrentRenderMode(1);assert p.SetCurrentRenderFormatAndCodec('mp4','H264')
assert p.SetRenderSettings(dict(TargetDir=str(out),CustomName='Clothes-Grab-Reveal-Polish',SelectAllFrames=False,MarkIn=t.GetStartFrame(),MarkOut=t.GetStartFrame()+1148,FormatWidth=1080,FormatHeight=1920,FrameRate=50,ExportVideo=True,ExportAudio=True))
job=p.AddRenderJob();assert job;assert p.StartRendering(job)
while p.IsRenderingInProgress():print(p.GetRenderJobStatus(job),flush=True);time.sleep(4)
status=p.GetRenderJobStatus(job);print(status,flush=True);assert status['JobStatus']=='Complete'
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')

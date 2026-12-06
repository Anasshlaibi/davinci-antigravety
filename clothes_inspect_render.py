exec(open('inspect_smile.py').read().split('report=')[0])
import time
assert p.GetName()=='Untitled Project 147'
out=Path('clothes-grab').resolve();out.mkdir(exist_ok=True)
print([(i.GetName(),i.GetStart()-t.GetStartFrame(),i.GetProperty()) for i in t.GetItemListInTrack('video',1) if i.GetName()!='Smooth Cut'],flush=True)
assert not p.IsRenderingInProgress();assert p.SetCurrentRenderMode(1);assert p.SetCurrentRenderFormatAndCodec('mp4','H264')
assert p.SetRenderSettings(dict(TargetDir=str(out),CustomName='Before-Clothes-Accent',SelectAllFrames=False,MarkIn=t.GetStartFrame(),MarkOut=t.GetStartFrame()+1148,FormatWidth=540,FormatHeight=960,FrameRate=50,ExportVideo=True,ExportAudio=True))
job=p.AddRenderJob();assert job;assert p.StartRendering(job)
while p.IsRenderingInProgress():print(p.GetRenderJobStatus(job),flush=True);time.sleep(4)
print(p.GetRenderJobStatus(job),flush=True)

exec(open('inspect_smile.py').read().split('report=')[0])
import time
assert p.GetName()=='Untitled Project 145' and t.GetName()=='Secret Meeting - Final Polish - No Date'
out=Path('parking-finish').resolve()
assert not p.IsRenderingInProgress()
assert p.SetCurrentRenderMode(1);assert p.SetCurrentRenderFormatAndCodec('mp4','H264')
assert p.SetRenderSettings(dict(TargetDir=str(out),CustomName='Secret-Meeting-Final-No-Date',SelectAllFrames=False,MarkIn=t.GetStartFrame(),MarkOut=t.GetEndFrame()-1,FormatWidth=1080,FormatHeight=1920,FrameRate=59.94,ExportVideo=True,ExportAudio=True))
job=p.AddRenderJob();assert job;assert p.StartRendering(job)
while p.IsRenderingInProgress():
 print(p.GetRenderJobStatus(job),flush=True);time.sleep(3)
status=p.GetRenderJobStatus(job);print(status,flush=True);assert status.get('JobStatus')=='Complete'
r.OpenPage('edit');r.GetProjectManager().SaveProject()

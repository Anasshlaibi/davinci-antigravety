exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 144' and t.GetName()=='Timeline 1';assert not p.IsRenderingInProgress()
assert t.GetTrackCount('video')==1 and t.GetTrackCount('audio')==2
base=t.GetStartFrame();oldend=t.GetEndFrame()
def snap():return [(typ,tr,[(i.GetName(),i.GetStart(),i.GetEnd(),i.GetLeftOffset()) for i in t.GetItemListInTrack(typ,tr)]) for typ in ['video','audio'] for tr in range(1,2 if typ=='video' else 3)]
before=snap();assert r.GetProjectManager().SaveProject()
backup=t.DuplicateTimeline('Timeline 1 - Before Little Face Gag');assert backup;assert p.SetCurrentTimeline(t)
assert t.AddTrack('video');t.SetTrackName('video',2,'LITTLE FACE / nostril eyes')
assert t.AddTrack('audio','stereo');t.SetTrackName('audio',3,'LITTLE FACE / boing + blink')
out=Path('beach-vlog/nose-gag').resolve();mp=p.GetMediaPool()
for typ,track,file in [(1,2,'Nose-and-Mouth-Little-Face.mp4'),(2,3,'Little-Face-Boing-and-Blink.wav')]:
 media=mp.ImportMedia([str(out/file)])[0];assert media
 result=mp.AppendToTimeline([dict(mediaPoolItem=media,startFrame=0,endFrame=42,recordFrame=base+74,mediaType=typ,trackIndex=track)])
 assert result and result[0].GetStart()==base+74 and result[0].GetDuration()==42
assert snap()==before and t.GetEndFrame()==oldend
t.AddMarker(74,'Pink','LITTLE FACE / nostrils become eyes','42-frame doodle puppet; original clips and dialogue unchanged',42)
assert r.GetProjectManager().SaveProject();r.OpenPage('edit');t.SetCurrentTimecode('01:00:03:12')
print('Little Face gag added at 2.96–4.64s. Backup saved. Original clips, dialogue and timing preserved.',flush=True)

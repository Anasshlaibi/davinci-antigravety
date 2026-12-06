exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='photos' and t.GetName()=='Town Team - Your Previous Edit - Working Copy'
assert not p.IsRenderingInProgress()
base=t.GetStartFrame();assert t.GetEndFrame()-base==445
def audio_snapshot():
 return [(tr,i.GetName(),i.GetStart(),i.GetEnd(),i.GetLeftOffset()) for tr in range(1,t.GetTrackCount('audio')+1) for i in t.GetItemListInTrack('audio',tr)]
audio=audio_snapshot()
tail=[(i.GetName(),i.GetStart(),i.GetEnd()) for i in t.GetItemListInTrack('video',1) if i.GetStart()>=base+133]
selected=[i for i in t.GetItemListInTrack('video',1) if base+75<=i.GetStart()<base+133]
assert len(selected)==6 and selected[0].GetStart()==base+75 and selected[-1].GetEnd()==base+133
assert r.GetProjectManager().SaveProject()
backup=t.DuplicateTimeline('Town Team - Before Repeated Left Right Movement');assert backup
assert p.SetCurrentTimeline(t)
out=Path('photos-fashion/repeated-slide').resolve()
media=p.GetMediaPool().ImportMedia([str(out/'Left-Right-Left-Right-Movement.mp4'),str(out/'Front-Facing-After-Repeats.mp4')]);assert len(media)==2
assert t.DeleteClips(selected,False)
for m,pos,dur in zip(media,[75,120],[45,13]):
 result=p.GetMediaPool().AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=dur,recordFrame=base+pos,mediaType=1,trackIndex=1)])
 assert result and result[0].GetStart()==base+pos and result[0].GetDuration()==dur
 result[0].SetProperty('ZoomX',1.0);result[0].SetProperty('ZoomY',1.0)
assert audio==audio_snapshot()
assert tail==[(i.GetName(),i.GetStart(),i.GetEnd()) for i in t.GetItemListInTrack('video',1) if i.GetStart()>=base+133]
assert t.GetEndFrame()==base+445
for frame in list((t.GetMarkers() or {}).keys()):
 if 75<=frame<133:t.DeleteMarkerAtFrame(frame)
for frame,name,dur in [(75,'LEFT — slide from left',10),(85,'RIGHT — slide from right',11),(96,'LEFT — repeat',10),(106,'RIGHT — repeat',14),(120,'FRONT — full frame',13)]:t.AddMarker(frame,'Orange',name,'Repeated directional movement matched to reference audio',dur)
assert r.GetProjectManager().SaveProject();r.OpenPage('edit');t.SetCurrentTimecode('01:00:03:00')
print('Applied LEFT RIGHT LEFT RIGHT. Audio and all video from frame 133 onward unchanged. Saved backup and working copy.',flush=True)

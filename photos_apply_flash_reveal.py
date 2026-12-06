exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='photos' and t.GetName()=='Town Team - Working Copy - Before White Frame Update'
assert r.GetProjectManager().SaveProject()
original=t;t=original.DuplicateTimeline('Town Team - Flash Reveal - Combustible');assert t;assert p.SetCurrentTimeline(t)
base=t.GetStartFrame();out=Path('photos-fashion/flash-reveal').resolve()
audio=[(tr,i.GetName(),i.GetStart(),i.GetEnd()) for tr in range(1,t.GetTrackCount('audio')+1) for i in t.GetItemListInTrack('audio',tr)]
selected=[i for i in t.GetItemListInTrack('video',1) if 146<=i.GetStart()-base<256]
assert len(selected)==10 and selected[-1].GetEnd()==base+256
tail=[(i.GetName(),i.GetStart(),i.GetEnd()) for i in t.GetItemListInTrack('video',1) if i.GetStart()>=base+256]
media=p.GetMediaPool().ImportMedia([str(out/'Fashion-Flash-Reveal-Montage.mp4')])[0];assert media
assert t.DeleteClips(selected,False)
result=p.GetMediaPool().AppendToTimeline([dict(mediaPoolItem=media,startFrame=0,endFrame=110,recordFrame=base+146,mediaType=1,trackIndex=1)])
assert result and result[0].GetDuration()==110
for k,v in dict(ZoomX=1.,ZoomY=1.,Pan=0.,Tilt=0.).items():result[0].SetProperty(k,v)
assert tail==[(i.GetName(),i.GetStart(),i.GetEnd()) for i in t.GetItemListInTrack('video',1) if i.GetStart()>=base+256]
assert audio==[(tr,i.GetName(),i.GetStart(),i.GetEnd()) for tr in range(1,t.GetTrackCount('audio')+1) for i in t.GetItemListInTrack('audio',tr)]
for f,name in [(146,'WHITE SUBJECT REVEAL'),(166,'OUTFIT SNAP ZOOM'),(188,'DOUBLE EXPOSURE'),(209,'PORTRAIT PUNCH'),(228,'SLICED PHOTO REVEAL')]:t.AddMarker(f,'Pink',name,'',1)
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')
print('New Flash Reveal timeline saved. Original version, audio, intro and later photo bursts preserved.',flush=True)

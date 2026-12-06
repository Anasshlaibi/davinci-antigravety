exec(open('inspect_smile.py').read().split('report=')[0])
assert t.GetName()=='Lead With Impact - More Footage - Short Titles'
base=t.GetStartFrame();total=t.GetEndFrame()-base
audio=t.GetItemListInTrack('audio',1);assert len(audio)==1
print('AUDIO',audio[0].GetName(),audio[0].GetDuration(),flush=True)
t.SetTrackLock('audio',1,False)
assert t.DeleteClips(audio,False)
assert not t.GetItemListInTrack('audio',1)
m=p.GetMediaPool().ImportMedia([str(Path('lwi-revision/Music-More-Footage.wav').resolve())])[0]
p.GetMediaPool().AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=total,recordFrame=base,trackIndex=1,mediaType=2)])
audio=t.GetItemListInTrack('audio',1)
assert len(audio)==1 and audio[0].GetDuration()==total
for frame in list((t.GetMarkers() or {}).keys()):t.DeleteMarkerAtFrame(frame)
for j,i in enumerate(t.GetItemListInTrack('video',2)):t.AddMarker(i.GetStart()-base,'Pink',['CONNECT','GROW','INSPIRE'][j],'',i.GetDuration())
for frame,label in [(0,'WHY — 3 seconds'),(total-300,'IMPACT — 3 seconds'),(total-150,'THANK YOU — 3 seconds')]:t.AddMarker(frame,'Blue',label,'',150)
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')

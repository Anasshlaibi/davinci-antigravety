exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='photos' and t.GetName()=='Town Team - Your Previous Edit - Working Copy'
base=t.GetStartFrame()
items=[i for i in t.GetItemListInTrack('video',1) if 75<=i.GetStart()-base<133]
assert len(items)==2
media={i.GetName():i.GetMediaPoolItem() for i in items}
assert t.DeleteClips(items,False)
for name,pos,dur in [('Left-Right-Left-Right-Movement.mp4',75,45),('Front-Facing-After-Repeats.mp4',120,13)]:
 result=p.GetMediaPool().AppendToTimeline([dict(mediaPoolItem=media[name],startFrame=0,endFrame=dur,recordFrame=base+pos,mediaType=1,trackIndex=1)])
 assert result and result[0].GetName()==name and result[0].GetDuration()==dur
 result[0].SetProperty('ZoomX',1.0);result[0].SetProperty('ZoomY',1.0)
assert t.GetEndFrame()==base+445
assert r.GetProjectManager().SaveProject()
print('Verified source mapping by filename.',flush=True)

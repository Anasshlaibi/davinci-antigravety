exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 147' and t.GetName()=='Clothes - Grab Reveal Polish'
out=Path('clothes-grab').resolve();base=t.GetStartFrame()
old=[i for i in t.GetItemListInTrack('video',3) if i.GetName() in ['Hood-Pull.mov','Fabric-Pull.mov']];assert len(old)==2
assert t.DeleteClips(old,False)
for name,start,count in [('Hood-Pull-Soft',716,24),('Fabric-Pull-Soft',811,26)]:
 m=p.GetMediaPool().ImportMedia([str(out/(name+'.mov'))])[0];assert m.SetClipProperty('Alpha mode','Straight')
 result=p.GetMediaPool().AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=count,recordFrame=base+start,mediaType=1,trackIndex=3)])
 assert result and result[0].GetDuration()==count
assert r.GetProjectManager().SaveProject()

exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 151'
out=Path('iris-review/power').resolve();assert (out/'Iris-Power-Graphics.mov').exists()
assert not p.IsRenderingInProgress()
assert r.GetProjectManager().SaveProject()
variant=t.DuplicateTimeline('Iris - Black Friday - Power Talking Head');assert variant;assert p.SetCurrentTimeline(variant);t=variant
# Replace the previous graphics and synthetic accents on this duplicate.
for typ,tr in [('video',2),('audio',2)]:
 items=t.GetItemListInTrack(typ,tr) or []
 if items:assert t.DeleteClips(items,False)
mp=p.GetMediaPool();base=t.GetStartFrame();count=t.GetEndFrame()-base
for name,typ,tr in [('Iris-Power-Graphics.mov',1,2),('Iris-Sound-Design.wav',2,2)]:
 m=mp.ImportMedia([str(out/name)])[0];assert m
 result=mp.AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=count,recordFrame=base,mediaType=typ,trackIndex=tr)]);assert result
t.SetTrackName('video',2,'IRIS / clock - calendar - flash - gift')
t.SetTrackName('audio',2,'IRIS / F SOOND designed cues')
# The original cuts already provide natural places for emphatic punch-ins.
zooms=[1.0,1.10,1.18,1.0,1.09,1.15,1.035,1.10,1.04]
items=[i for i in t.GetItemListInTrack('video',1) if i.GetMediaPoolItem()]
for i,z in zip(items,zooms):
 assert i.SetProperty('ZoomX',z);assert i.SetProperty('ZoomY',z)
t.SetCurrentTimecode('01:00:07:25');r.OpenPage('edit');assert r.GetProjectManager().SaveProject()
print('Saved',t.GetName(),t.GetEndFrame()-base)

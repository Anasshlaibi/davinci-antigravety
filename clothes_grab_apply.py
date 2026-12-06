exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 147' and t.GetName()=='Timeline 1';assert not p.IsRenderingInProgress()
def snap(t):
 return [(typ,tr,i.GetName(),i.GetStart(),i.GetEnd(),i.GetLeftOffset()) for typ in ['video','audio'] for tr in range(1,t.GetTrackCount(typ)+1) for i in t.GetItemListInTrack(typ,tr)]
before=snap(t);assert r.GetProjectManager().SaveProject()
original=t;t=t.DuplicateTimeline('Clothes - Grab Reveal Polish');assert t;assert p.SetCurrentTimeline(t)
assert snap(t)==before
assert t.AddTrack('video');track=t.GetTrackCount('video');assert track==3
out=Path('clothes-grab').resolve();cues=json.loads((out/'effect-cues.json').read_text());base=t.GetStartFrame()
for name,start,count,kind in cues:
 media=p.GetMediaPool().ImportMedia([str(out/(name+'.mov'))])[0];assert media
 media.SetClipProperty('Alpha mode','Straight')
 result=p.GetMediaPool().AppendToTimeline([dict(mediaPoolItem=media,startFrame=0,endFrame=count,recordFrame=base+start,mediaType=1,trackIndex=track)])
 assert result and result[0].GetStart()==base+start and result[0].GetDuration()==count
 result[0].SetProperty('ZoomX',1.);result[0].SetProperty('ZoomY',1.)
 t.AddMarker(start,'Cyan',name.replace('-',' ').upper(),'Clothing-only accent; original edit preserved',count)
assert [row for row in snap(t) if not(row[0]=='video' and row[1]==3)]==before
assert r.GetProjectManager().SaveProject();r.OpenPage('edit');t.SetCurrentTimecode('01:00:10:03')
print('Saved Clothes - Grab Reveal Polish; original picture/audio edit unchanged; 3 garment overlays added.',flush=True)

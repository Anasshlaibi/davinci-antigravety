exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='photos' and t.GetName()=='Town Team - After Hours Photo Session - 24s'
assert not p.IsRenderingInProgress()
out=Path('photos-fashion/v2').resolve();mp=p.GetMediaPool();original=t
t=original.DuplicateTimeline('Town Team - White Prints and Sound Design - V2');assert t;assert p.SetCurrentTimeline(t)
base=t.GetStartFrame();plain=json.loads((out/'plain-runs.json').read_text());media={}
def imported(name):
 if name not in media:media[name]=mp.ImportMedia([str(out/name)])[0]
 return media[name]
changed=0
for item in t.GetItemListInTrack('video',1):
 name=item.GetName();start=item.GetStart()-base
 if name.startswith('Pose-') and (90<=start<182 or 240<=start<285 or 345<=start<381 or 405<=start<525):
  n=int(name[5:9]);duration=item.GetDuration();before=item.GetStart(),item.GetEnd()
  assert item.AddTake(imported(f'Frames-{n}.mp4'),0,duration)
  assert item.SelectTakeByIndex(item.GetTakesCount());assert item.FinalizeTake()
  assert (item.GetStart(),item.GetEnd())==before
  item.SetProperty('ZoomX',1);item.SetProperty('ZoomY',1);changed+=1
grid=next(i for i in t.GetItemListInTrack('video',1) if i.GetName()=='Contact-Sheet.mp4')
pos=grid.GetStart();assert t.DeleteClips([grid],False)
result=mp.AppendToTimeline([dict(mediaPoolItem=imported('White-Editorial-Contact-Sheet.mp4'),startFrame=0,endFrame=60,recordFrame=pos,mediaType=1,trackIndex=1)])
assert result and result[0].GetDuration()==60
audio=[]
for tr in range(1,t.GetTrackCount('audio')+1):
 t.SetTrackLock('audio',tr,False);audio.extend(t.GetItemListInTrack('audio',tr) or [])
assert t.DeleteClips(audio,False)
while t.GetTrackCount('audio')<6:assert t.AddTrack('audio','stereo')
categories={'Camera':2,'Paper':3,'Cloth':4,'Impact':5,'Transition':6}
for track,name in [(1,'100 BPM — Music'),(2,'Camera mechanics and shutters'),(3,'Paper / print landings'),(4,'Clothes and curtain movement'),(5,'Low impacts'),(6,'Vinyl and transition accents')]:t.SetTrackName('audio',track,name)
def addaudio(m,frames,pos,track):
 r=mp.AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=frames,recordFrame=pos,mediaType=2,trackIndex=track)])
 assert r and r[0] and r[0].GetDuration()==frames
addaudio(imported('Beat-With-Sound-Design-Ducks.wav'),600,base,1)
events=json.loads((out/'sound-events.json').read_text())
for e in events:addaudio(imported(e['file']),e['frames'],base+e['at'],categories[e['category']])
assert t.GetEndFrame()-base==600
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')
print('Revised',changed,'photo clips;',len(events),'sound cues across 5 effects tracks',flush=True)

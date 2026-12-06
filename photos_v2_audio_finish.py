exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='photos' and t.GetName()=='Town Team - White Prints and Sound Design - V2'
out=Path('photos-fashion/v2').resolve();mp=p.GetMediaPool();base=t.GetStartFrame()
clips=[]
for tr in range(1,t.GetTrackCount('audio')+1):t.SetTrackLock('audio',tr,False);clips.extend(t.GetItemListInTrack('audio',tr) or [])
assert t.DeleteClips(clips,False)
events=json.loads((out/'sound-events.json').read_text())
lanes={'Camera':[2],'Paper':[3],'Cloth':[4],'Impact':[5],'Transition':[6]};ends={tr:0 for tr in range(2,7)}
def add(name,frames,start,track):
 m=mp.ImportMedia([str(out/name)])[0]
 result=mp.AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=frames,recordFrame=base+start,mediaType=2,trackIndex=track)])
 assert result and result[0]
 item=result[0];assert item.GetStart()==base+start and item.GetDuration()==frames,(name,item.GetStart(),item.GetDuration(),start,frames)
add('Beat-With-Sound-Design-Ducks.wav',600,0,1)
for e in events:
 category=e['category'];available=[tr for tr in lanes[category] if ends[tr]<=e['at']]
 if not available:
  assert t.AddTrack('audio','stereo');track=t.GetTrackCount('audio');lanes[category].append(track);ends[track]=0
  t.SetTrackName('audio',track,f'{category} — layer {len(lanes[category])}')
 else:track=available[0]
 add(e['file'],e['frames'],e['at'],track);ends[track]=e['at']+e['frames']
assert t.GetEndFrame()-base==600
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')
print('Installed',len(events),'timed sound cues on',t.GetTrackCount('audio'),'audio tracks',flush=True)

exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 144';assert not p.IsRenderingInProgress()
original=t;original_name=t.GetName();original_end=t.GetEndFrame()
original_items=[(typ,tr,[(i.GetName(),i.GetStart(),i.GetEnd()) for i in t.GetItemListInTrack(typ,tr)]) for typ in ['video','audio'] for tr in range(1,t.GetTrackCount(typ)+1)]
assert r.GetProjectManager().SaveProject()
out=Path('beach-vlog').resolve();plan=json.load(open(out/'edit-plan.json'));mp=p.GetMediaPool()
t=mp.CreateEmptyTimeline('Anas & Hiba - Casablanca Mini Vlog');assert t;assert p.SetCurrentTimeline(t)
for k,v in dict(useCustomSettings='1',timelineResolutionWidth='1080',timelineResolutionHeight='1920',timelineFrameRate='25').items():assert t.SetSetting(k,v),(k,v)
base=t.GetStartFrame();cache={}
def media(path):
 path=str(Path(path).resolve())
 if path not in cache:cache[path]=mp.ImportMedia([path])[0]
 return cache[path]
def add(path,pos,frames,typ=1,track=1):
 m=media(path)
 result=mp.AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=frames,recordFrame=base+pos,mediaType=typ,trackIndex=track)])
 assert result and result[0].GetStart()==base+pos and result[0].GetDuration()==frames,(path,frames)
 return result[0]
for s in plan['shots']:
 item=add(out/'assets'/s['asset'],s['start'],s['frames'])
 if s.get('path'):item.GetMediaPoolItem().SetMetadata('Comments',f"Source: {s['path']} | source time {s['source']:.2f}s | {s['kind']}")
assert t.AddTrack('video');t.SetTrackName('video',1,'STORY / selected moments');t.SetTrackName('video',2,'CUTAWAYS / voices continue')
for s in json.load(open(out/'covers.json')):add(out/'assets'/s['asset'],s['start'],s['frames'],track=2)
while t.GetTrackCount('audio')<3:assert t.AddTrack('audio','stereo')
for track,name,label in [(1,'Voices-and-Location.wav','VOICES / original location audio'),(2,'Music-Ducked.wav','MUSIC / ducked under voices'),(3,'Waves-and-Accents.wav','SEA / transitions')]:
 add(out/name,0,plan['frames'],2,track);t.SetTrackName('audio',track,label)
for frame,name in [(0,'FAST TEASER'),(90,'CASABLANCA / ANAS & HIBA'),(175,'ON OUR WAY'),(1180,'BY THE SEA'),(2040,'PHOTO DIARY'),(2685,'GOLDEN HOUR'),(2900,'CASA AFTER DARK'),(4035,'A DAY WELL SPENT')]:t.AddMarker(frame,'Orange',name,'Original source timeline preserved',1)
assert t.GetEndFrame()==base+plan['frames'];assert len(t.GetItemListInTrack('video',1))==len(plan['shots'])
assert original.GetName()==original_name and original.GetEndFrame()==original_end
assert original_items==[(typ,tr,[(i.GetName(),i.GetStart(),i.GetEnd()) for i in original.GetItemListInTrack(typ,tr)]) for typ in ['video','audio'] for tr in range(1,original.GetTrackCount(typ)+1)]
assert r.GetProjectManager().SaveProject();r.OpenPage('edit');t.SetCurrentTimecode('01:00:03:15')
(out/'resolve-result.json').write_text(json.dumps(dict(project=p.GetName(),timeline=t.GetName(),original_timeline=original_name,start=base,end=t.GetEndFrame(),duration=plan['duration'],cuts=len(plan['shots'])),indent=2))
print('Saved vertical 2:45 mini vlog, 46 selects, 3 cutaways, separate voice/music/sea tracks. Original timeline untouched.',flush=True)

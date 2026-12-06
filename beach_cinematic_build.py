exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 144' and t.GetName()=='Timeline 1';assert not p.IsRenderingInProgress()
old=t
def snapshot(t):return [(typ,tr,[(i.GetName(),i.GetStart(),i.GetEnd(),i.GetLeftOffset()) for i in t.GetItemListInTrack(typ,tr)]) for typ in ['video','audio'] for tr in range(1,t.GetTrackCount(typ)+1)]
before=snapshot(old);assert r.GetProjectManager().SaveProject()
out=Path('beach-vlog/cinematic').resolve();plan=json.load(open(out/'plan.json'));mp=p.GetMediaPool()
t=mp.CreateEmptyTimeline('Anas & Hiba - Cinematic Comedy Cut');assert t;assert p.SetCurrentTimeline(t)
for k,v in dict(useCustomSettings='1',timelineResolutionWidth='1080',timelineResolutionHeight='1920',timelineFrameRate='25').items():assert t.SetSetting(k,v)
base=t.GetStartFrame();cache={}
def add(path,start,count,typ=1,track=1,offset=0):
 path=str(Path(path).resolve())
 if path not in cache:cache[path]=mp.ImportMedia([path])[0]
 result=mp.AppendToTimeline([dict(mediaPoolItem=cache[path],startFrame=offset,endFrame=offset+count,recordFrame=base+start,mediaType=typ,trackIndex=track)])
 assert result and result[0].GetStart()==base+start and result[0].GetDuration()==count,(path,count)
 return result[0]
add(out/'Your-Edited-Opening.mp4',0,179)
for s in plan['shots']:
 item=add(out/'assets'/s['asset'],s['start'],s['frames'])
 if s.get('path'):item.GetMediaPoolItem().SetMetadata('Comments',f"Original: {s['path']} @ {s['source']}s | cinematic pass / {s['kind']}")
assert t.AddTrack('video');t.SetTrackName('video',1,'STORY / cinematic selects');t.SetTrackName('video',2,'CUTAWAYS / final wink')
for s in json.load(open(out/'covers.json')):add(out/'assets'/s['asset'],s['start'],s['frames'],track=2)
callback=add(out/'Little-Face-Final-Wink.mov',plan['shots'][-1]['start'],plan['shots'][-1]['frames'],track=2)
callback.GetMediaPoolItem().SetClipProperty('Alpha mode','Straight')
while t.GetTrackCount('audio')<4:assert t.AddTrack('audio','stereo')
for tr,file,label in [(1,'Cinematic-Voices-and-Opening.wav','VOICES / your edited opening + conversations'),(2,'Your-Song-Cinematic-Mix.wav','MUSIC / your chosen song'),(3,'Cinematic-Sea-and-Accents.wav','SEA / transitions')]:add(out/file,0,plan['frames'],2,tr);t.SetTrackName('audio',tr,label)
boing=add(Path('beach-vlog/nose-gag/Little-Face-Boing-and-Blink.wav'),plan['shots'][-1]['start']+20,8,2,4,6)
boing.SetProperty('Volume',-12)
t.SetTrackName('audio',4,'FINAL WINK / soft comic accent')
for frame,name in [(0,'YOUR OPENING / preserved'),(179,'CASABLANCA / cinematic title')]:t.AddMarker(frame,'Orange',name,'Original Timeline 1 kept intact',1)
for s in plan['shots']:
 if s['label']:t.AddMarker(s['start'],'Cyan',s['label'].upper(),s['kind'],1)
t.AddMarker(plan['shots'][-1]['start'],'Pink','FINAL LITTLE-FACE CALLBACK','Short wink; no change to your original gag',1)
assert t.GetEndFrame()==base+plan['frames'] and snapshot(old)==before
assert r.GetProjectManager().SaveProject();r.OpenPage('edit');t.SetCurrentTimecode('01:00:07:04')
(out/'resolve-result.json').write_text(json.dumps(dict(timeline=t.GetName(),original=old.GetName(),duration=plan['duration'],shots=len(plan['shots'])+1,opening_seconds=179/25),indent=2))
print('Cinematic Comedy Cut saved:',plan['duration'],'seconds. Timeline 1 and your original opening preserved.',flush=True)

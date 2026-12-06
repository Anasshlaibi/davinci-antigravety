exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 144';assert not p.IsRenderingInProgress()
old=t;assert 'Casablanca' in old.GetName()
def snapshot(t):return [(typ,tr,[(i.GetName(),i.GetStart(),i.GetEnd(),i.GetLeftOffset()) for i in t.GetItemListInTrack(typ,tr)]) for typ in ['video','audio'] for tr in range(1,t.GetTrackCount(typ)+1)]
before=snapshot(old);assert r.GetProjectManager().SaveProject()
out=Path('beach-vlog/creative').resolve();plan=json.load(open(out/'plan.json'));mp=p.GetMediaPool()
t=mp.CreateEmptyTimeline('Anas & Hiba - Casablanca Creative Cut');assert t;assert p.SetCurrentTimeline(t)
for k,v in dict(useCustomSettings='1',timelineResolutionWidth='1080',timelineResolutionHeight='1920',timelineFrameRate='25').items():assert t.SetSetting(k,v)
base=t.GetStartFrame();cache={}
def add(path,start,count,typ=1,track=1):
 path=str(path.resolve())
 if path not in cache:cache[path]=mp.ImportMedia([path])[0]
 result=mp.AppendToTimeline([dict(mediaPoolItem=cache[path],startFrame=0,endFrame=count,recordFrame=base+start,mediaType=typ,trackIndex=track)])
 assert result and result[0].GetStart()==base+start and result[0].GetDuration()==count,(path,count)
 return result[0]
add(out/'assets'/plan['shots'][0]['asset'],0,5)
for s in plan['shots']:
 item=add(out/'assets'/s['asset'],s['start'],s['frames'])
 if s.get('path'):item.GetMediaPoolItem().SetMetadata('Comments',f"Original: {s['path']} @ {s['source']}s | {s['fx']} | beat-grid edit")
 if s['fx'] in ['cutout','title','photo','end','triptych','split']:t.AddMarker(s['start'],'Pink',s['fx'].upper()+' / '+s['clip'],'123 BPM / supplied track',1)
while t.GetTrackCount('audio')<3:assert t.AddTrack('audio','stereo')
for tr,name,label in [(1,'Creative-Voices.wav','VOICES / your day'),(2,'Your-Song-Beat-Edit.wav','YOUR SONG / 123 BPM'),(3,'Creative-Waves-and-SFX.wav','WAVES / creative accents')]:add(out/name,0,plan['frames'],2,tr);t.SetTrackName('audio',tr,label)
t.SetTrackName('video',1,'CREATIVE CUT / smiles + city + sea')
assert t.GetEndFrame()==base+plan['frames'];assert snapshot(old)==before
assert r.GetProjectManager().SaveProject();r.OpenPage('edit');t.SetCurrentTimecode('01:00:00:00')
(out/'resolve-result.json').write_text(json.dumps(dict(timeline=t.GetName(),original=old.GetName(),duration=plan['duration'],shots=len(plan['shots']),music='User supplied TikTok MP3'),indent=2))
print('Creative Cut saved; current version with your music change preserved. Duration',plan['duration'],flush=True)

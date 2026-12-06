exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='photos'
assert not p.IsRenderingInProgress()
original=next(p.GetTimelineByIndex(j) for j in range(1,p.GetTimelineCount()+1) if p.GetTimelineByIndex(j).GetName()=='Timeline 1');out=Path('photos-fashion').resolve();mp=p.GetMediaPool()
media={}
def walk(folder):
 for m in folder.GetClipList() or []:media[m.GetName()]=m
 for sub in folder.GetSubFolderList() or []:walk(sub)
walk(mp.GetRootFolder())
if t.GetName()=='Town Team - After Hours Photo Session - 24s':
 existing=t.GetItemListInTrack('video',1)
 assert t.DeleteClips(existing,False)
else:t=mp.CreateEmptyTimeline('Town Team - After Hours Photo Session - 24s')
assert t
assert p.SetCurrentTimeline(t)
for k,v in dict(useCustomSettings='1',timelineResolutionWidth='1080',timelineResolutionHeight='1920',timelineFrameRate='25',timelineInputResMismatchBehavior='scaleToFill').items():t.SetSetting(k,v)
base=t.GetStartFrame();cursor=base;edl=[]
def add(name,dur,offset=0,zoom=1,kind=1,track=1,pos=None):
 global cursor
 result=mp.AppendToTimeline([dict(mediaPoolItem=media[name],startFrame=offset,endFrame=offset+dur,recordFrame=cursor if pos is None else pos,trackIndex=track,mediaType=kind)])
 assert result and result[0],name
 item=result[0];assert item.GetDuration()==dur,(name,item.GetDuration(),dur)
 if kind==1:
  item.SetProperty('Scaling',3);item.SetProperty('ZoomX',zoom);item.SetProperty('ZoomY',zoom)
 if pos is None:
  edl.append(dict(name=name,start=cursor-base,frames=dur));cursor+=dur
 return item
entry=add('PAT_4872.MOV',90,offset=127)
source=original.GetItemListInTrack('video',1)[0]
props=source.GetProperty()
for key in ['ZoomX','ZoomY','Pan','Tilt','RotationAngle']:entry.SetProperty(key,props[key])
source.CopyGrades([entry])
def photo(n,dur,zoom=1):
 name=f'Pose-{n}.mp4'
 if name not in media:media[name]=mp.ImportMedia([str(out/name)])[0]
 return add(name,dur,zoom=zoom)
# Camera enters the booth, then each pose begins to move in photographic bursts.
for n,dur in [(4873,12),(4874,4),(4875,4),(4876,4),(4878,4),(4879,4),(4880,4),(4881,24)]:photo(n,dur)
for n in range(4882,4898):photo(n,2)
photo(4898,28,1.025)
photo(4904,30,1.03);photo(4909,15,1.24)
for n in range(4910,4916):photo(n,3,1.05)
photo(4916,6,1.05);photo(4917,6,1.05)
for filename in ['Contact-Sheet.mp4','Town-Team-Hero-End.mp4','Town-Team-Original-Beat.wav','Town-Team-Shutters-And-Transitions.wav']:
 media[filename]=mp.ImportMedia([str(out/filename)])[0]
grid=add('Contact-Sheet.mp4',60)
for n in range(4935,4947):photo(n,3)
photo(4944,24,1.04)
for n in range(4947,4971):photo(n,2)
photo(4970,12)
for n,dur,z in [(4844,10,1),(4845,10,1),(4846,10,1),(4854,5,1),(4855,5,1),(4856,5,1),(4857,5,1),(4858,10,1.03)]:photo(n,dur,z)
add('Town-Team-Hero-End.mp4',75)
assert cursor-base==600,(cursor-base)
# Original score and named library effects are kept on separate editable tracks.
add('Town-Team-Original-Beat.wav',600,kind=2,pos=base)
assert t.AddTrack('audio','stereo')
add('Town-Team-Shutters-And-Transitions.wav',600,kind=2,track=2,pos=base)
for start,duration,name in [(0,90,'ENTER THE BOOTH'),(90,60,'SHUTTER / BOOTH'),(150,60,'STOP-MOTION WALK'),(210,75,'HERO + GARMENT DETAILS'),(285,60,'CONTACT SHEET'),(345,60,'CAR POSE BURST'),(405,60,'GARDEN RUN'),(465,60,'TEE / CAP'),(525,75,'TOWN TEAM HERO')]:
 t.AddMarker(start,'Orange',name,'100 BPM original beat',duration)
assert t.GetEndFrame()-base==600
(out/'edit-plan.json').write_text(json.dumps({'timeline':t.GetName(),'fps':25,'frames':600,'shots':edl},indent=2))
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')
print('Built Town Team 24-second cut with',len(edl),'video edits',flush=True)

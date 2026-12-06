exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='photos'
assert not p.IsRenderingInProgress()
old=next(p.GetTimelineByIndex(j) for j in range(1,p.GetTimelineCount()+1) if p.GetTimelineByIndex(j).GetName()=='Town Team - Left Right and White Flash - Trend');out=Path('photos-fashion/source-review/update').resolve();mp=p.GetMediaPool()
if t.GetName()=='Town Team - Full Source Selects - Audio Synced':
 existing=t.GetItemListInTrack('video',1);assert len(existing)==1;assert t.DeleteClips(existing,False)
else:t=mp.CreateEmptyTimeline('Town Team - Full Source Selects - Audio Synced')
assert t;assert p.SetCurrentTimeline(t)
for key,value in dict(useCustomSettings='1',timelineResolutionWidth='1080',timelineResolutionHeight='1920',timelineFrameRate='25').items():t.SetSetting(key,value)
base=t.GetStartFrame();cursor=base;media={};edits=[]
def add(path,frames,offset=0,kind=1,track=1,pos=None):
 global cursor
 path=str(Path(path).resolve())
 if path not in media:media[path]=mp.ImportMedia([path])[0]
 sourceframes=round(frames*float(media[path].GetClipProperty('FPS'))/25) if kind==1 else frames
 result=mp.AppendToTimeline([dict(mediaPoolItem=media[path],startFrame=offset,endFrame=offset+sourceframes,mediaType=kind,trackIndex=track,recordFrame=cursor if pos is None else pos)])
 assert result and result[0];item=result[0];assert item.GetDuration()==frames
 if kind==1:item.SetProperty('Scaling',3)
 if pos is None:edits.append(dict(path=path,start=cursor-base,frames=frames));cursor+=frames
 return item
store=add(r'D:\editing\reels\PAT_4806.MOV',20,offset=125)
for key,value in dict(ZoomX=.57,ZoomY=.57,RotationAngle=90).items():store.SetProperty(key,value)
assert store.GetNodeGraph().SetLUT(1,r'anass2\Log to Rec709\N-Log Full_to_Rec.709_Erik.cube')
source=old.GetItemListInTrack('video',1)[0]
entry=add(source.GetMediaPoolItem().GetClipProperty('File Path'),55,source.GetLeftOffset()+20)
for key in ['ZoomX','ZoomY','Pan','Tilt','RotationAngle']:entry.SetProperty(key,source.GetProperty()[key])
assert source.CopyGrades([entry])
cues=json.loads((out/'source-select-cues.json').read_text())
for cue in cues:add(out/f'Select-{cue["photo"]}.mp4',cue['frames'])
assert cursor-base==185
flash=add(out/'New-Hero-4867.mp4',20)
for n in range(4950,4970):add(Path('photos-fashion/v2')/f'Frames-{n}.mp4',2)
for _ in range(2):add('photos-fashion/v2/Frames-4969.mp4',2)
assert cursor-base==249
add(out/'White-Editorial-Contact-Sheet.mp4',58)
add(out/'New-Hero-4630.mp4',20)
cap=add('photos-fashion/trend/Hero-4860.mp4',16)
assert cap.ImportFusionComp(str(Path('photos-fashion/trend/White-Silhouette-1.comp').resolve()));assert cap.LoadFusionCompByName(cap.GetFusionCompNameList()[-1])
for n in range(4882,4898):add(Path('photos-fashion/v2')/f'Frames-{n}.mp4',2)
add('photos-fashion/v2/Frames-4897.mp4',2)
add(out/'New-Hero-4764.mp4',11)
assert cursor-base==388
add('photos-fashion/trend/Trend-Town-Team-End.mp4',60)
assert cursor-base==448
c=flash.AddFusionComp();assert c;c.Lock()
try:
 mask=c.AddTool('PolylineMask');mask.SetAttrs({'TOOLS_Name':'NewWhiteSubjectMask'});mask.SetInput('SoftEdge',.001)
 white=c.AddTool('Background');white.SetAttrs({'TOOLS_Name':'WhiteSubjectFlash'})
 for key,value in dict(UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftRed=1,TopLeftGreen=1,TopLeftBlue=1,TopLeftAlpha=1).items():white.SetInput(key,value)
 white.ConnectInput('EffectMask',mask)
 merge=c.AddTool('Merge');merge.SetAttrs({'TOOLS_Name':'SubjectToNatural'})
 merge.ConnectInput('Background',c.FindTool('MediaIn1'));merge.ConnectInput('Foreground',white)
 merge.Blend.SetExpression('max(1-time/3,0)');c.FindTool('MediaOut1').ConnectInput('Input',merge)
finally:c.Unlock()
assert flash.ExportFusionComp(str(out/'New-Subject-White-Flash.comp'),1)
add(out/'Trend-Reference-Music.wav',448,kind=2,pos=base)
assert t.AddTrack('audio','stereo');add(out/'Trend-Camera-Paper-Accents.wav',448,kind=2,track=2,pos=base)
for j,cue in enumerate(cues):t.AddMarker(75+cue['arrival'],'Pink',f'SYNC {j+1:02d} / '+('LEFT' if cue['direction']<0 else 'RIGHT'),f'DSC_{cue["photo"]}.JPG — photo lands on music accent',1)
for frame,name,dur in [(0,'STORE / BOOTH',75),(185,'NEW FRONTAL PHOTO / WHITE FLASH',20),(249,'WHITE PRINTS',58),(307,'CLOTHING FLAT LAY',20),(388,'TOWN TEAM',60)]:t.AddMarker(frame,'Orange',name,'',dur)
(out/'edit-plan.json').write_text(json.dumps({'timeline':t.GetName(),'frames':448,'fps':25,'edits':edits,'cues':cues},indent=2))
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')
print('Full-source revision built',len(edits),'clips',flush=True)

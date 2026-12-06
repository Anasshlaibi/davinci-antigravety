exec(open('inspect_smile.py').read().split('report=')[0])
import subprocess
assert p.GetName()=='photos' and t.GetName()=='Town Team - White Prints - EGO Music'
assert not p.IsRenderingInProgress()
old=t;out=Path('photos-fashion/trend').resolve();mp=p.GetMediaPool()
subprocess.run(['ffmpeg','-v','error','-y','-i',str(Path('photos-fashion/Town-Team-Hero-End.mp4').resolve()),'-vf','setpts=0.8*PTS,fps=25','-frames:v','60','-an','-c:v','libx264','-preset','fast','-crf','17',str(out/'Trend-Town-Team-End.mp4')],check=True)
t=mp.CreateEmptyTimeline('Town Team - Left Right and White Flash - Trend');assert t;assert p.SetCurrentTimeline(t)
for key,value in dict(useCustomSettings='1',timelineResolutionWidth='1080',timelineResolutionHeight='1920',timelineFrameRate='25').items():t.SetSetting(key,value)
base=t.GetStartFrame();cursor=base;media={};edits=[]
def add(path,frames,offset=0,kind=1,track=1,pos=None):
 global cursor
 path=str(Path(path).resolve())
 if path not in media:media[path]=mp.ImportMedia([path])[0]
 result=mp.AppendToTimeline([dict(mediaPoolItem=media[path],startFrame=offset,endFrame=offset+frames,mediaType=kind,trackIndex=track,recordFrame=cursor if pos is None else pos)])
 assert result and result[0];item=result[0];assert item.GetDuration()==frames
 if kind==1:item.SetProperty('Scaling',3)
 if pos is None:edits.append(dict(path=path,start=cursor-base,frames=frames));cursor+=frames
 return item
source=old.GetItemListInTrack('video',1)[0]
entry=add(source.GetMediaPoolItem().GetClipProperty('File Path'),75,source.GetLeftOffset()+15)
for key in ['ZoomX','ZoomY','Pan','Tilt','RotationAngle']:entry.SetProperty(key,source.GetProperty()[key])
assert source.CopyGrades([entry])
for cue in json.loads((out/'direction-cues.json').read_text()):add(out/f'Direction-{cue["photo"]}.mp4',cue['frames'])
flash1=add(out/'Hero-4904.mp4',18)
for n in range(4950,4970):add(Path('photos-fashion/v2')/f'Frames-{n}.mp4',2)
add('photos-fashion/v2/White-Editorial-Contact-Sheet.mp4',60)
add(out/'Hero-4909.mp4',16)
flash2=add(out/'Hero-4860.mp4',16)
for n in range(4882,4898):add(Path('photos-fashion/v2')/f'Frames-{n}.mp4',2)
add(out/'Hero-4939.mp4',23)
add(out/'Trend-Town-Team-End.mp4',60)
assert cursor-base==448,cursor-base
mask_points=[[(58,768),(59,640),(65,540),(70,492),(73,463),(89,416),(99,402),(84,393),(79,372),(83,341),(102,317),(137,288),(156,268),(175,275),(181,244),(177,216),(183,189),(197,165),(212,141),(244,123),(281,117),(306,120),(338,125),(366,143),(383,163),(394,194),(391,218),(376,241),(371,264),(379,288),(382,303),(363,310),(360,326),(349,337),(344,353),(325,365),(320,377),(330,400),(341,439),(348,480),(361,537),(375,582),(388,633),(400,676),(424,768)],[(0,77),(120,47),(190,44),(232,35),(302,39),(338,61),(358,96),(373,129),(383,157),(359,161),(369,184),(378,215),(386,254),(391,286),(415,290),(432,302),(432,768),(93,768),(101,642),(99,539),(107,454),(101,414),(72,403),(36,403),(21,386),(11,359),(0,330)]]
for j,(item,points) in enumerate(zip([flash1,flash2],mask_points)):
 c=item.AddFusionComp();assert c;c.Lock()
 try:
  mask=c.AddTool('PolylineMask');assert mask;mask.SetAttrs({'TOOLS_Name':'WhiteSilhouetteMask'})
  mask.SetInput('SoftEdge',.001)
  pts=','.join('{Linear=true,X='+str(x/432-.5)+',Y='+str(.5-y/768)+'}' for x,y in points)
  c.Execute('local m=comp:FindTool("WhiteSilhouetteMask"); m.Polyline=Polyline{Closed=true,Points={'+pts+'}}')
  white=c.AddTool('Background');white.SetAttrs({'TOOLS_Name':'WhiteBodyFlash'})
  for key,value in dict(UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftRed=1,TopLeftGreen=1,TopLeftBlue=1,TopLeftAlpha=1).items():white.SetInput(key,value)
  white.ConnectInput('EffectMask',mask)
  merge=c.AddTool('Merge');merge.SetAttrs({'TOOLS_Name':'SilhouetteToNatural'})
  merge.ConnectInput('Background',c.FindTool('MediaIn1'));merge.ConnectInput('Foreground',white)
  merge.Blend.SetExpression('max(1-time/3,0)');c.FindTool('MediaOut1').ConnectInput('Input',merge)
 finally:c.Unlock()
 path=str(out/f'White-Silhouette-{j}.comp');assert item.ExportFusionComp(path,1)
 assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
add(out/'Trend-Reference-Music.wav',448,kind=2,pos=base)
assert t.AddTrack('audio','stereo')
add(out/'Trend-Camera-Paper-Accents.wav',448,kind=2,track=2,pos=base)
t.SetTrackName('audio',1,'Left / Right — supplied trend audio');t.SetTrackName('audio',2,'Camera, paper and flash accents')
for frame,name,dur in [(0,'ENTER',75),(75,'LEFT / RIGHT — different photo each cue',108),(183,'WHITE SILHOUETTE → NORMAL',18),(201,'MOVING PHOTO FRAMES',40),(241,'WHITE PRINTS',60),(301,'GARMENT DETAIL',16),(317,'SECOND WHITE FLASH',16),(333,'STRAIGHT PHOTO RUN',32),(388,'TOWN TEAM',60)]:t.AddMarker(frame,'Orange',name,'',dur)
(out/'trend-edit-plan.json').write_text(json.dumps(dict(project=p.GetName(),timeline=t.GetName(),frames=448,fps=25,edits=edits),indent=2))
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')
print('Trend edit saved',len(edits),'shots',448/25,'seconds',flush=True)

import json,subprocess,datetime
from pathlib import Path
import numpy as np
from scipy.io import wavfile
exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 151' and t.GetName()=='Iris - Modular Animations - Refined'
assert not p.IsRenderingInProgress()
out=Path('iris-review/transparent-music').resolve();out.mkdir(exist_ok=True)
assert r.GetProjectManager().SaveProject()
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
assert r.GetProjectManager().ExportProject(p.GetName(),str(out/f'Before-Clear-Background-{stamp}.drp'))
mp=p.GetMediaPool();base=t.GetStartFrame()
items=t.GetItemListInTrack('video',2)
# Keep the user's V1 trim changes. Only overlay items are adjusted.
short={2:150,3:105,4:125,7:145}
changes=[]
for idx,item in enumerate(items):
 olddur=item.GetDuration();newdur=short.get(idx,olddur)
 c=item.GetFusionCompByIndex(item.GetFusionCompCount());assert c
 c.Lock()
 try:
  # Use a completely transparent foundation; no full-frame shading remains.
  shade=c.FindTool('Soft_Readability');assert shade
  shade.SetInput('TopLeftAlpha',0)
  c.FindTool('Illustration').ConnectInput('Background',c.FindTool('Transparent'))
  # Put compact diagrams above him only in the wide shots, with face clearance.
  motion=c.FindTool('MOVE_SCALE_COMPLETE_ANIMATION')
  if idx==2:
   motion.SetInput('Size',.82)
   motion.Center.SetExpression('Point(.5,.99+.008*(1-(1-min(max(time/16,0),1))^3))')
  if idx==3:
   motion.SetInput('Size',.84)
   motion.Center.SetExpression('Point(.5,1.0+.008*(1-(1-min(max(time/16,0),1))^3))')
  # The shorter clips have their own exits, so each ends with a complete fade.
  c.FindTool('Entry_Exit').Blend.SetExpression(f'min(max(time/12,0),1)*min(max(({newdur}-time)/11,0),1)')
 finally:c.Unlock()
 path=str(out/f'{idx+1:02}-Transparent.comp');assert item.ExportFusionComp(path,item.GetFusionCompCount())
 if newdur!=olddur:
  media=item.GetMediaPoolItem();record=item.GetStart();source=item.GetLeftOffset()
  assert t.DeleteClips([item],False)
  item=mp.AppendToTimeline([dict(mediaPoolItem=media,startFrame=source,endFrame=source+newdur,recordFrame=record,mediaType=1,trackIndex=2)])[0]
 assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1]);item.SetClipColor('Orange')
 fresh=item.GetFusionCompByIndex(item.GetFusionCompCount());assert fresh.FindTool('Soft_Readability').GetInput('TopLeftAlpha')==0
 changes.append(dict(name=item.GetName(),start=(item.GetStart()-base)/50,duration=item.GetDuration()/50,previous_duration=olddur/50,upper=idx in [2,3],background_alpha=0))
# Pick a restrained 110 BPM track already in the user's music library.
music=next(q for q in Path('D:/editing/bk music').glob('*New_Horizons*110_Bpm*.aac') if 'Copy.aac' not in q.name)
duration=(t.GetEndFrame()-base)/50;sr=48000
raw=subprocess.check_output(['ffmpeg','-v','error','-ss','12','-i',str(music),'-t',str(duration),'-af','loudnorm=I=-30:TP=-9:LRA=6','-ar',str(sr),'-ac','2','-f','f32le','pipe:1'])
a=np.frombuffer(raw,np.float32).reshape(-1,2).copy();n=round(duration*sr)
if len(a)<n:a=np.pad(a,((0,n-len(a)),(0,0)))
a=a[:n];x=np.arange(n)/sr
env=np.minimum(x/.75,1)*np.minimum((duration-x)/1.1,1)
# Keep the hook particularly open; the bed comes forward after Iris is named.
env*=.5+.5*np.clip((x-3.4)/.7,0,1)
a*=np.maximum(env,0)[:,None]
path=out/'New-Horizons-110BPM-Under-Dialogue.wav';wavfile.write(path,sr,(np.clip(a,-1,1)*32767).astype(np.int16))
assert t.AddTrack('audio','stereo');tr=t.GetTrackCount('audio');t.SetTrackName('audio',tr,'MUSIC / New Horizons 110 BPM / quiet bed')
m=mp.ImportMedia([str(path)])[0];assert mp.AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=round(duration*50),recordFrame=base,mediaType=2,trackIndex=tr)])
(out/'changes.json').write_text(json.dumps(dict(overlays=changes,music_source=str(music),music_start=12,music_loudness_target=-30,video_exported=False),indent=2),encoding='utf8')
t.SetCurrentTimecode('01:00:06:25');r.OpenPage('edit');assert r.GetProjectManager().SaveProject()
print(json.dumps(dict(overlays=changes,music_track=tr,music_source=str(music),timeline=t.GetName()),indent=2))

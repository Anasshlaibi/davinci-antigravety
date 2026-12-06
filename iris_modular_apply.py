import json,subprocess,datetime
import numpy as np
from scipy.io import wavfile
print('Connecting to Resolve',flush=True)
exec(open('inspect_smile.py').read().split('report=')[0])
print('Connected',p.GetName(),t.GetName(),flush=True)
assert p.GetName()=='Untitled Project 151';assert not p.IsRenderingInProgress()
out=Path('iris-review/modular').resolve();specs=json.loads((out/'clips.json').read_text())
assert r.GetProjectManager().SaveProject()
print('Project saved',flush=True)
assert r.GetProjectManager().ExportProject(p.GetName(),str(out/'Before-Modular-Refinement.drp'))
print('Backup saved',flush=True)
t=t.DuplicateTimeline('Iris - Modular Animations - Refined');assert t;assert p.SetCurrentTimeline(t)
for typ in ['video','audio']:
 for tr in range(2,t.GetTrackCount(typ)+1):
  items=t.GetItemListInTrack(typ,tr) or []
  if items:assert t.DeleteClips(items,False)
mp=p.GetMediaPool();base=t.GetStartFrame()
O=(1,.57,.10);WH=(1,.985,.95);BK=(.018,.022,.03)
# Native editable titles: word, vertical position in the 720x1280 design, size, color.
titles=[
 [('BLACK FRIDAY',1080,.063,WH),('24H ?',950,.045,WH),('ZHAM & STRESS ?',1138,.031,O)],
 [('iris.ma',920,.055,BK),('TOUT NOVEMBRE',1050,.052,WH)],
 [('NOVEMBRE',819,.026,BK),('30',927,.16,BK),('JOURS COMPLETS',1016,.027,BK)],
 [('NOVEMBRE',819,.026,BK),('DU 1ER AU 30',1120,.040,WH)],
 [('CHAQUE VENDREDI',822,.057,O),('RENDEZ-VOUS SPÉCIAL',1090,.029,WH)],
 [('VENTES FLASH',1080,.064,O),('SÉLECTION DE PRODUITS',1138,.029,WH)],
 [('PRIX IMBATTABLES',1055,.057,O),('SÉLECTION DE PRODUITS',1116,.029,WH)],
 [('CADEAUX',1080,.067,O),('DU 15 AU 30 NOVEMBRE',1138,.031,WH)],
 [('L’AFFAIRE',925,.056,WH),('DIAL BSEH',990,.062,O),('iris.ma',1090,.079,WH)],
]
for idx,s in enumerate(specs):
 m=mp.ImportMedia([s['path']])[0];assert m
 item=mp.AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=s['frames'],recordFrame=base+round(s['st']*50),mediaType=1,trackIndex=2)])[0]
 item.SetClipColor('Orange')
 c=item.AddFusionComp();assert c;c.Lock()
 try:
  c.SetPrefs({'Comp.FrameFormat.Width':1080,'Comp.FrameFormat.Height':1920,'Comp.FrameFormat.Rate':50})
  def node(kind,name,**kw):
   n=c.AddTool(kind);n.SetAttrs({'TOOLS_Name':name})
   for k,v in kw.items():n.SetInput(k,v)
   return n
  def merge(name,b,f):
   n=node('Merge',name);n.ConnectInput('Background',b);n.ConnectInput('Foreground',f);return n
  trans=node('Background','Transparent',UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftAlpha=0,TopLeftRed=0,TopLeftGreen=0,TopLeftBlue=0)
  shade=node('Background','Soft_Readability',UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftAlpha=.22,TopLeftRed=.01,TopLeftGreen=.016,TopLeftBlue=.025)
  mask=node('RectangleMask','Soft_Falloff',Center={1:.5,2:.035},Width=1.4,Height=.42,SoftEdge=.23);shade.ConnectInput('EffectMask',mask)
  fg=merge('Illustration',shade,c.FindTool('MediaIn1'))
  for j,(word,y,size,col) in enumerate(titles[idx]):
   n=node('TextPlus',f'EDIT_TEXT_{j+1}',UseFrameFormatSettings=0,Width=1080,Height=1920,StyledText=word,Font='Arial',Style='Bold',Size=size,Center={1:.5,2:1-y/1280},Red1=col[0],Green1=col[1],Blue1=col[2],Alpha1=1)
   fg=merge(f'Text_{j+1}',fg,n)
  motion=node('Transform','MOVE_SCALE_COMPLETE_ANIMATION',Size=1)
  motion.ConnectInput('Input',fg)
  # A short settle, followed by a still hold; no perpetual wobble.
  motion.Center.SetExpression('Point(.5,.488+.012*(1-(1-min(max(time/16,0),1))^3))')
  final=merge('Entry_Exit',trans,motion)
  end=s['frames'];final.Blend.SetExpression(f'min(max(time/12,0),1)*min(max(({end}-time)/11,0),1)')
  c.FindTool('MediaOut1').ConnectInput('Input',final)
 finally:c.Unlock()
 path=str(out/(s['name']+'.comp'));assert item.ExportFusionComp(path,1);assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
 print('Added',s['name'],flush=True)
# Sound cues become individual clips; overlapping cues use a second SFX track.
if t.GetTrackCount('audio')<3:t.AddTrack('audio','stereo')
cues=json.loads(Path('iris-review/power/sound-cues.json').read_text(encoding='utf8'));sr=48000;cache={};ends={2:0,3:0}
for j,e in enumerate(cues):
 path=e['path']
 if path not in cache:
  raw=subprocess.check_output(['ffmpeg','-v','error','-i',path,'-vn','-ar',str(sr),'-ac','2','-f','f32le','pipe:1']);cache[path]=np.frombuffer(raw,np.float32).reshape(-1,2).copy()
 a=cache[path];env=np.max(np.abs(a),axis=1);hit=np.flatnonzero(env>max(env.max()*.14,.0001));start=max(0,int(hit[0])-1200) if len(hit) else 0
 a=a[start:start+round(e['duration']*sr)].copy();a*=e['peak']/max(float(np.max(np.abs(a))),1e-6)
 fade=min(3360,len(a)//4);a[-fade:]*=np.linspace(1,0,fade)[:,None];a[:100]*=np.linspace(0,1,100)[:,None]
 # Remove the repeated click run; the Friday cards enter gently as a group.
 if 13.2<e['time']<14:continue
 f=out/f"SFX {j+1:02} - {e['name']}.wav";wavfile.write(f,sr,(np.clip(a,-1,1)*32767).astype(np.int16))
 st=round(e['time']*50);dur=round(len(a)/sr*50);tr=2 if st>=ends[2] else 3;ends[tr]=st+dur
 m=mp.ImportMedia([str(f)])[0];assert mp.AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=dur,recordFrame=base+st,mediaType=2,trackIndex=tr)])
t.SetTrackName('video',2,'EDITABLE / separate animation clips')
t.SetTrackName('audio',2,'SFX / individual cues');t.SetTrackName('audio',3,'SFX / overlapping accents')
t.SetCurrentTimecode('01:00:08:00');r.OpenPage('edit');assert r.GetProjectManager().SaveProject()
print('Saved',t.GetName(),flush=True)

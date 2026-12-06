import datetime,subprocess,json
import numpy as np
from scipy.io import wavfile
exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 151' and t.GetName()=='Iris - Modular Animations - Refined'
assert not p.IsRenderingInProgress()
out=Path('iris-review/sign-flight').resolve();out.mkdir(exist_ok=True)
assert r.GetProjectManager().SaveProject()
assert r.GetProjectManager().ExportProject(p.GetName(),str(out/('Before-Sign-Flight-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.drp')))
item=t.GetItemListInTrack('video',2)[-1];assert item.GetDuration()==97
assert item.ExportFusionComp(str(out/'Previous-Outro.comp'),item.GetFusionCompCount())
c=item.AddFusionComp();assert c;c.Lock();c.StartUndo('Logo rises from shop sign and assembles')
def node(kind,name,**kw):
 n=c.AddTool(kind);assert n,kind;n.SetAttrs({'TOOLS_Name':name})
 for k,v in kw.items():n.SetInput(k,v)
 return n
def merge(name,bg,fg):
 n=node('Merge',name);n.ConnectInput('Background',bg);n.ConnectInput('Foreground',fg);return n
def smooth(a,b):
 u=f'min(max((time-{a})/{b-a},0),1)';return f'({u}*{u}*(3-2*{u}))'
def bez(v,q):return f'((1-{q})^3*{v[0]}+3*(1-{q})^2*{q}*{v[1]}+3*(1-{q})*{q}^2*{v[2]}+{q}^3*{v[3]})'
try:
 c.SetPrefs({'Comp.FrameFormat.Width':1080,'Comp.FrameFormat.Height':1920,'Comp.FrameFormat.Rate':50})
 canvas=node('Background','TRANSPARENT_CANVAS',UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftRed=0,TopLeftGreen=0,TopLeftBlue=0,TopLeftAlpha=0)
 image=node('Loader','OFFICIAL_LOGO_ARTWORK',Clip=str(Path('iris-review/logo-outro/Iris-Official-Logo.png').resolve()))
 key=node('LumaKeyer','REMOVE_WHITE_CARD',Low=.87,High=.97,Invert=1,PostMultiplyImage=1);key.ConnectInput('Input',image)
 final=canvas
 parts=[
  ('IRIS',85,205,665,365,8,36,[.46,.13,.12,.35],[.916,.80,.26,.28],.84,.87),
  ('MA',770,210,340,175,12,42,[.84,.99,1.0,.80],[.886,.78,.30,.28],.84,.87),
  ('SLOGAN',85,60,1030,95,16,48,[.55,1.11,1.1,.50],[.815,.72,.18,.155],.84,.78),
 ]
 for name,x,y,w,h,a,b,xs,ys,ss,es in parts:
  crop=node('Crop','ISOLATE_'+name,XOffset=x,YOffset=y,XSize=w,YSize=h,KeepCentered=0,KeepAspect=0);crop.ConnectInput('Input',key)
  fg=crop
  if name in ['MA','SLOGAN']:
   recolor=node('Custom','VIDEO_REVERSE_'+name)
   recolor.ConnectInput('Image1',crop)
   for ch,expr in [('RedExpression','r1'),('GreenExpression','g1'),('BlueExpression','b1')]:
    recolor.SetInput(ch,'0.97*a1' if name=='SLOGAN' else f'({expr}+(0.97-{expr})*max(0,min(1,(0.55-r1)*10)))*a1')
   recolor.SetInput('AlphaExpression','a1');fg=recolor
  glow=node('SoftGlow','SIGN_ENERGY_'+name,Threshold=.08,Gain=1.1,XGlowSize=5,YGlowSize=5)
  glow.ConnectInput('Input',fg);glow.Blend.SetExpression('.10+.28*exp(-time/15)')
  m=merge('MOVE_'+name,final,glow);q=smooth(a,b)
  m.Center.SetExpression(f'Point({bez(xs,q)},{bez(ys,q)})')
  m.Size.SetExpression(f'{ss}+({es}-{ss})*{q}+.035*exp(-abs(time-{b})/10)*sin((time-{b})/5)')
  m.Angle.SetExpression(f'{-8 if name=="IRIS" else 7}*sin({q}*3.14159)')
  m.Blend.SetExpression('min(max(time/5,0),1)');m.SetInput('MotionBlur',1);m.SetInput('Quality',4);m.SetInput('ShutterAngle',140)
  final=m
 # A final diagonal gleam passes through the assembled mark only.
 sweep=node('RectangleMask','FINAL_GLEAM_PATH',Width=.045,Height=.34,Angle=-20,SoftEdge=.04)
 sweep.Center.SetExpression(f'Point(-.15+1.3*{smooth(52,75)},.26)')
 shine=node('BrightnessContrast','LOGO_LIGHT_SWEEP',Brightness=.2,Gain=1.18,ProcessAlpha=0);shine.ConnectInput('Input',final);shine.ConnectInput('EffectMask',sweep)
 c.FindTool('MediaOut1').ConnectInput('Input',shine)
finally:c.EndUndo(True);c.Unlock()
path=str(out/'IRIS-Sign-Flight-Editable.comp');assert item.ExportFusionComp(path,item.GetFusionCompCount());assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
# Two light accents, with dialogue kept clear.
mp=p.GetMediaPool();base=t.GetStartFrame();sr=48000
fx=[(26.43,Path('F:/SOOND/EssentialSFX_-_LandonBTW/Whooshes/WHOOSH 12.wav'),.60,.065),(27.15,Path('F:/SOOND/EssentialSFX_-_LandonBTW/Digital_Analog/DIGITAL ANALOG 11.wav'),.32,.045)]
for j,(st,source,dur,peak) in enumerate(fx):
 raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(source),'-ar',str(sr),'-ac','2','-f','f32le','pipe:1']);a=np.frombuffer(raw,np.float32).reshape(-1,2).copy()
 env=np.max(np.abs(a),axis=1);hit=np.flatnonzero(env>env.max()*.12);start=max(0,int(hit[0])-1200) if len(hit) else 0;a=a[start:start+round(dur*sr)]
 a*=peak/max(float(np.max(np.abs(a))),1e-6);fade=min(3000,len(a)//4);a[-fade:]*=np.linspace(1,0,fade)[:,None];a[:100]*=np.linspace(0,1,100)[:,None]
 pth=out/f'Logo-Fly-{j+1}.wav';wavfile.write(pth,sr,(a*32767).astype(np.int16));media=mp.ImportMedia([str(pth)])[0]
 assert mp.AppendToTimeline([dict(mediaPoolItem=media,startFrame=0,endFrame=round(len(a)/sr*50),recordFrame=base+round(st*50),mediaType=2,trackIndex=2)])
t.SetCurrentTimecode('01:00:27:30');r.OpenPage('edit');assert r.GetProjectManager().SaveProject()
print('Sign-flight outro saved, separate IRIS / MA / slogan paths, no video export',flush=True)

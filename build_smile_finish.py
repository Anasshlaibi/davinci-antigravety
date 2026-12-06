import os,sys,json,time
from pathlib import Path
ROOT=Path(__file__).parent; OUT=ROOT/'smile-finish';OUT.mkdir(exist_ok=True)
os.environ['RESOLVE_SCRIPT_LIB']=r'C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll'
sys.path.insert(0,r'C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules')
import DaVinciResolveScript as d
r=d.scriptapp('Resolve');pm=r.GetProjectManager();p=pm.GetCurrentProject();assert p.GetName()=='smile'
original=p.GetCurrentTimeline();assert original.GetName()=='Timeline 1'
t=original.DuplicateTimeline('SMILE - Photo Impact Finish');assert t;p.SetCurrentTimeline(t)
mp=p.GetMediaPool();assert t.AddTrack('video');track=t.GetTrackCount('video');t.SetTrackName('video',track,'PHOTO IMPACT - editable Fusion')
media=mp.ImportMedia([str(ROOT/'smile-photo-carrier.mp4')]);assert media
item=mp.AppendToTimeline([dict(mediaPoolItem=media[0],startFrame=0,endFrame=100,mediaType=1,trackIndex=track,recordFrame=t.GetStartFrame()+186)])[0]
assert item.GetDuration()==100
c=item.AddFusionComp();assert c;c.SetPrefs({'Comp.FrameFormat.Width':1440,'Comp.FrameFormat.Height':1080})
def node(kind,name,x=0,y=0):
 n=c.AddTool(kind,x,y);assert n;n.SetAttrs({'TOOLS_Name':name});return n
def vals(n,**kw):
 for k,v in kw.items():n.SetInput(k,v)
def expr(n,k,v):getattr(n,k).SetExpression(v)
def ease(a,b):return f'(1-(1-min(max((time-{a})/{b-a},0),1))^3)'
def bg(name,color,alpha=1):
 n=node('Background',name);vals(n,UseFrameFormatSettings=0);vals(n,Width=1440,Height=1080,TopLeftRed=color[0],TopLeftGreen=color[1],TopLeftBlue=color[2],TopLeftAlpha=alpha);return n
def merge(name,b,f,x=0):
 n=node('Merge',name,x,0);assert n.ConnectInput('Background',b);assert n.ConnectInput('Foreground',f);return n
c.Lock();c.StartUndo('Photo impact finish')
try:
 final=bg('CharcoalPaper',(.025,.029,.025))
 for idx,(file,start,angle,settle) in enumerate([('DSC_4791.JPG',0,-3,6),('DSC_4792.JPG',8,4,7),('DSC_4795.JPG',20,-5,8),('DSC_4797.JPG',40,2,9)]):
  transparent=bg('Clear'+str(idx),(0,0,0),0)
  paper=bg('PhotoBorder'+str(idx),(.96,.95,.91))
  mask=node('RectangleMask','PaperShape'+str(idx));vals(mask,Width=.88,Height=.82,Center={1:.5,2:.51});paper.ConnectInput('EffectMask',mask)
  card=merge('Paper'+str(idx),transparent,paper)
  loader=node('Loader','Photo'+str(idx),idx*4,4);vals(loader,Clip=str(Path(r'D:\editing\reels')/file))
  card=merge('ImageInBorder'+str(idx),card,loader);vals(card,Size=1200/6048,Center={1:.5,2:.52})
  layer=merge('ImpactPhoto'+str(idx),final,card,idx*4+2)
  expr(layer,'Blend',f'iif(time>={start},1,0)')
  if idx<2:
   expr(layer,'Size',f'1.28-.22*{ease(start,start+settle)}')
  elif idx==2:
   expr(layer,'Size',f'1.10-.16*{ease(start,start+settle)}')
  else:
   expr(layer,'Size',f'1.12-.19*{ease(start,start+settle)}+.018*{ease(55,96)}')
  expr(layer,'Angle',f'{angle}*(1-{ease(start,start+settle)})+{(-3 if idx==2 else 0)}*{ease(start,start+settle)}')
  expr(layer,'Center',f'Point(.5+{(.065 if idx%2 else -.065)}*(1-{ease(start,start+settle)}),.5)')
  final=layer
 label=node('TextPlus','EditorialTag');vals(label,UseFrameFormatSettings=0);vals(label,Width=1440,Height=1080,StyledText='SMILE.',Font='Segoe UI',Style='Bold',Size=.048,Center={1:.5,2:.075},Red1=.96,Green1=.95,Blue1=.91,Alpha1=1)
 final=merge('TagReveal',final,label,20);expr(final,'Blend',ease(45,53))
 # A single opening camera flash, not a repeated strobe.
 flash=bg('CameraFlash',(1,1,1));final=merge('ShutterHit',final,flash,22);expr(final,'Blend','max(0,0.7-time/2)')
 # White closing wipe joins the existing white brand end card.
 white=bg('EndCardBridge',(1,1,1));wipe=node('RectangleMask','ClosingShutter');vals(wipe,Width=1,Center={1:.5,2:.5});expr(wipe,'Height',f'{ease(96,100)}');white.ConnectInput('EffectMask',wipe)
 final=merge('CloseToBrand',final,white,24)
 assert c.FindTool('MediaOut1').ConnectInput('Input',final)
 c.SetAttrs({'COMPN_RenderStart':0,'COMPN_RenderEnd':99})
finally:c.EndUndo(True);c.Unlock()
comp=OUT/'SMILE-Photo-Impact.comp';assert item.ExportFusionComp(str(comp),1)
assert item.ImportFusionComp(str(comp));names=item.GetFusionCompNameList();assert item.LoadFusionCompByName(names[-1])
t.SetCurrentTimecode('01:00:10:10');r.OpenPage('edit');assert pm.SaveProject()
(OUT/'edit.json').write_text(json.dumps(dict(project=p.GetName(),timeline=t.GetName(),id=t.GetUniqueId(),original=original.GetName(),start=186,end=286,frames=100,fps=25),indent=2))
print('Created',t.GetName(),flush=True)

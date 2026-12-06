import os, sys, json, time
from pathlib import Path
OUT=Path(__file__).parent/'devoteam-intro'
os.environ['RESOLVE_SCRIPT_LIB']=r'C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll'
sys.path.insert(0,r'C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules')
import DaVinciResolveScript as d
r=d.scriptapp('Resolve'); assert r
pm=r.GetProjectManager(); p=pm.GetCurrentProject(); mp=p.GetMediaPool()
name='Devoteam - Lead With Impact - Navy 5s'
assert not (OUT/'navy-intro.json').exists(), 'Navy version already exists'
t=mp.CreateEmptyTimeline(name); assert t
p.SetCurrentTimeline(t)
for k,v in dict(useCustomSettings='1',timelineResolutionWidth='1920',timelineResolutionHeight='1080',timelineFrameRate='50').items(): t.SetSetting(k,v)
path=r'C:\Users\HELIOS NEO 16\Downloads\loyhgog.png'
media=mp.ImportMedia([path]); assert media
item=mp.AppendToTimeline([dict(mediaPoolItem=media[0],startFrame=0,endFrame=250,mediaType=1,trackIndex=1,recordFrame=t.GetStartFrame())])[0]
assert item.GetDuration()==250
c=item.AddFusionComp(); assert c
c.SetPrefs({'Comp.FrameFormat.Width':1920,'Comp.FrameFormat.Height':1080})
def node(kind,name,x=0,y=0):
    n=c.AddTool(kind,x,y); n.SetAttrs({'TOOLS_Name':name}); return n
def vals(n,**kw):
    for k,v in kw.items(): n.SetInput(k,v)
def expr(n,key,v): getattr(n,key).SetExpression(v)
def ease(a,b): return f'(1-(1-min(max((time-{a})/{b-a},0),1))^3)'
def smooth(a,b):
    q=f'min(max((time-{a})/{b-a},0),1)'; return f'({q}^2*(3-2*{q}))'
def merge(name,bg,fg,x):
    n=node('Merge',name,x,0); assert n.ConnectInput('Background',bg); assert n.ConnectInput('Foreground',fg); return n
def bg(name,r,g,b):
    n=node('Background',name); vals(n,UseFrameFormatSettings=0); vals(n,Width=1920,Height=1080,TopLeftRed=r,TopLeftGreen=g,TopLeftBlue=b,TopLeftAlpha=1); return n
c.Lock(); c.StartUndo('Navy Devoteam intro')
try:
    canvas=bg('NavyCanvas',17/255,29/255,53/255)
    logo=node('Loader','NewDevoteamLogo',0,3); vals(logo,Clip=path)
    final=merge('LogoRevealAndReposition',canvas,logo,2)
    expr(final,'Size',f'(.86+.024*{ease(0,35)})*(1-.3665*{smooth(60,112)})')
    expr(final,'Center',f'Point(.5-.28*{smooth(60,112)},.5)')
    expr(final,'Blend',ease(0,24))
    lines=[('Organization','DEVOTEAM NEARSHORE MOROCCO',.025,'Bold',.74,80,116,(.66,.71,.79)),('MainTitle','LEAD WITH IMPACT',.056,'Bold',.635,83,119,(1,1,1)),('Edition','Career Managers Edition',.038,'Bold',.47,110,146,(1,1,1)),('Tagline','Leadership Starts With YOU.',.033,'Bold',.365,119,151,(.77,.81,.88)),('Date','20 OCTOBER 2026',.025,'Regular',.27,128,160,(.66,.71,.79))]
    for i,(label,text,size,style,y,a,b,col) in enumerate(lines):
        textnode=node('TextPlus',label,4+i*2,3)
        vals(textnode,StyledText=text,Font='Segoe UI',Style=style,Size=size,Red1=col[0],Green1=col[1],Blue1=col[2],Alpha1=1)
        expr(textnode,'Center',f'Point(.665,{y-.018}+.018*{ease(a,b+14)})')
        final=merge(label+'Reveal',final,textnode,4+i*2); expr(final,'Blend',ease(a,b))
    line=bg('PinkAccent',.914,.255,.369)
    mask=node('RectangleMask','AccentDrawOn',10,5); vals(mask,Center={1:.665,2:.552},Height=.004)
    expr(mask,'Width',f'.085*{ease(110,154)}'); line.ConnectInput('EffectMask',mask)
    final=merge('AccentReveal',final,line,16)
    out=c.FindTool('MediaOut1'); assert out.ConnectInput('Input',final)
    c.SetAttrs({'COMPN_RenderStart':0,'COMPN_RenderEnd':249})
finally:
    c.EndUndo(True); c.Unlock()
assert item.ExportFusionComp(str(OUT/'Lead-With-Impact-navy.comp'),1)
report=dict(project=p.GetName(),timeline=name,timeline_id=t.GetUniqueId(),frames=250,fps=50,logo=path)
(OUT/'navy-intro.json').write_text(json.dumps(report,indent=2))
assert pm.SaveProject()
assert not p.IsRenderingInProgress()
assert p.SetCurrentRenderMode(1)
assert p.SetCurrentRenderFormatAndCodec('mp4','H264')
assert p.SetRenderSettings(dict(TargetDir=str(OUT),CustomName='Lead-With-Impact-navy',SelectAllFrames=False,MarkIn=t.GetStartFrame(),MarkOut=t.GetStartFrame()+249,FormatWidth=1920,FormatHeight=1080,FrameRate=50,ExportVideo=True,ExportAudio=False))
job=p.AddRenderJob(); assert job; assert p.StartRendering(job)
while p.IsRenderingInProgress():
    print(p.GetRenderJobStatus(job),flush=True); time.sleep(3)
status=p.GetRenderJobStatus(job); print(status,flush=True); assert status.get('JobStatus')=='Complete'
t.SetCurrentTimecode('01:00:03:30'); r.OpenPage('edit'); pm.SaveProject()
print(json.dumps(report),flush=True)

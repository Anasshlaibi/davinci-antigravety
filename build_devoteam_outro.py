import os,sys,json,time
from pathlib import Path
OUT=Path(__file__).parent/'devoteam-intro'
os.environ['RESOLVE_SCRIPT_LIB']=r'C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll'
sys.path.insert(0,r'C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules')
import DaVinciResolveScript as d
r=d.scriptapp('Resolve'); assert r
pm=r.GetProjectManager(); p=pm.GetCurrentProject(); mp=p.GetMediaPool()
assert not (OUT/'outro.json').exists(),'Outro already exists'
t=p.GetCurrentTimeline()
if t and t.GetName()=='Devoteam - Thank You Outro - 8s':
    failed=t.GetItemListInTrack('video',1)
    assert len(failed)==1 and failed[0].GetFusionCompCount()==0
    assert t.DeleteClips(failed,False)
else:
    t=mp.CreateEmptyTimeline('Devoteam - Thank You Outro - 8s')
assert t
p.SetCurrentTimeline(t)
for k,v in dict(useCustomSettings='1',timelineResolutionWidth='1920',timelineResolutionHeight='1080',timelineFrameRate='50').items(): t.SetSetting(k,v)
path=r'C:\Users\HELIOS NEO 16\Downloads\loyhgog.png'
media=mp.ImportMedia([str(OUT/'outro-carrier.mp4')]); assert media
item=mp.AppendToTimeline([dict(mediaPoolItem=media[0],startFrame=0,endFrame=400,mediaType=1,trackIndex=1,recordFrame=t.GetStartFrame())])[0]
assert item.GetDuration()==400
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
def bg(name,red,green,blue):
    n=node('Background',name); vals(n,UseFrameFormatSettings=0); vals(n,Width=1920,Height=1080,TopLeftRed=red,TopLeftGreen=green,TopLeftBlue=blue,TopLeftAlpha=1); return n
c.Lock(); c.StartUndo('Devoteam animated thank-you outro')
try:
    canvas=bg('NavyCanvas',17/255,29/255,53/255); final=canvas
    lines=[('Dedication','TO OUR CAREER MANAGERS',.026,'Bold',.77,0,25,(.83,.64,.69)),('FirstLine',"Great Leaders Don't Just Lead.",.046,'Bold',.655,8,38,(1,1,1)),('SecondLine','They Inspire Others to Grow.',.046,'Bold',.545,18,48,(1,1,1)),('ThankYou','Thank You for Making an Impact!',.042,'Bold',.38,40,73,(1,1,1)),('Footer','LEAD WITH IMPACT • DEVOTEAM NEARSHORE',.024,'Regular',.275,53,85,(.68,.73,.81))]
    for i,(name,text,size,style,y,a,b,color) in enumerate(lines):
        n=node('TextPlus',name,2+i*2,3)
        vals(n,UseFrameFormatSettings=0); vals(n,Width=1920,Height=1080,StyledText=text,Font='Segoe UI',Style=style,Size=size,Red1=color[0],Green1=color[1],Blue1=color[2],Alpha1=1)
        expr(n,'Center',f'Point(.5,{y-.02}+.02*{ease(a,b+10)}+.012*{smooth(240,275)})')
        final=merge(name+'Reveal',final,n,2+i*2)
        expr(final,'Blend',f'{ease(a,b)}*(1-{smooth(240,275)})')
    line=bg('PinkAccent',.914,.255,.369)
    mask=node('RectangleMask','AccentDrawOn',10,5); vals(mask,Center={1:.5,2:.46},Height=.004)
    expr(mask,'Width',f'.09*{ease(30,68)}'); line.ConnectInput('EffectMask',mask)
    final=merge('AccentReveal',final,line,12); expr(final,'Blend',f'1-{smooth(240,275)}')
    logo=node('Loader','DevoteamLogo',14,3); vals(logo,Clip=path)
    final=merge('FinalLogoReveal',final,logo,14)
    expr(final,'Blend',ease(270,305)); expr(final,'Size',f'.80+.035*{ease(270,325)}')
    black=bg('BlackEnd',0,0,0)
    final=merge('FadeToBlack',final,black,16); expr(final,'Blend',smooth(360,395))
    out=c.FindTool('MediaOut1'); assert out.ConnectInput('Input',final)
    c.SetAttrs({'COMPN_RenderStart':0,'COMPN_RenderEnd':399})
finally:
    c.EndUndo(True); c.Unlock()
assert item.ExportFusionComp(str(OUT/'Devoteam-Thank-You-Outro.comp'),1)
(OUT/'outro.json').write_text(json.dumps(dict(project=p.GetName(),timeline=t.GetName(),timeline_id=t.GetUniqueId(),fps=50,frames=400),indent=2))
t.SetCurrentTimecode('01:00:03:00'); r.OpenPage('fusion');time.sleep(2);r.OpenPage('edit');pm.SaveProject()
print('Built outro',flush=True)

import os,sys,json,time
from pathlib import Path
OUT=Path(__file__).parent/'devoteam-intro'; OUT.mkdir(exist_ok=True)
os.environ['RESOLVE_SCRIPT_LIB']=r'C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll'
sys.path.insert(0,r'C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules')
import DaVinciResolveScript as d
r=d.scriptapp('Resolve'); assert r,'Open Resolve first'
pm=r.GetProjectManager(); p=pm.GetCurrentProject(); assert p
mp=p.GetMediaPool(); previous=p.GetCurrentTimeline()
name='Devoteam - Career Managers Morning - 5s'
existing=[p.GetTimelineByIndex(j) for j in range(1,p.GetTimelineCount()+1) if p.GetTimelineByIndex(j).GetName()==name]
assert not (OUT/'intro.json').exists(),'Completed intro exists; refusing overwrite'
t=existing[0] if existing else mp.CreateEmptyTimeline(name); assert t
p.SetCurrentTimeline(t)
t.SetSetting('useCustomSettings','1'); t.SetSetting('timelineResolutionWidth','1920'); t.SetSetting('timelineResolutionHeight','1080'); t.SetSetting('timelineFrameRate','50')
t.SetCurrentTimecode(t.GetStartTimecode())
if existing:
    old=t.GetItemListInTrack('video',1) or []
    assert len(old)==1 and old[0].GetDuration()==2500,'Unexpected existing content'
    assert t.DeleteClips(old,False)
logo_media=mp.ImportMedia([r'C:\Users\HELIOS NEO 16\Downloads\devoteam-logo-vector-png.png']); assert logo_media
items=mp.AppendToTimeline([dict(mediaPoolItem=logo_media[0],startFrame=0,endFrame=250,mediaType=1,trackIndex=1,recordFrame=t.GetStartFrame())]); assert items
item=items[0]
assert item.GetDuration()==250, f'Unexpected default composition length {item.GetDuration()}'
c=item.AddFusionComp(); assert c
c.Lock(); c.StartUndo('Devoteam five-second motion intro')
def node(kind,name,x,y):
    n=c.AddTool(kind,x,y); assert n,kind; n.SetAttrs({'TOOLS_Name':name}); return n
def vals(n,**v):
    for k,value in v.items(): n.SetInput(k,value)
def connect(n,key,source): assert n.ConnectInput(key,source)
def expr(n,key,value): getattr(n,key).SetExpression(value)
def progress(a,b): return f'min(max((time-{a})/{b-a},0),1)'
def ease(a,b): return f'(1-(1-{progress(a,b)})^3)'
def smooth(a,b): return f'({progress(a,b)}^2*(3-2*{progress(a,b)}))'
def merge(name,bg,fg,x,y):
    n=node('Merge',name,x,y); connect(n,'Background',bg); connect(n,'Foreground',fg); return n
try:
    bg=node('Background','WhiteCanvas',0,0)
    vals(bg,Width=1920,Height=1080,UseFrameFormatSettings=0,TopLeftRed=1,TopLeftGreen=1,TopLeftBlue=1,TopLeftAlpha=1)
    wash=node('Background','BrandTint',0,2)
    vals(wash,Width=1920,Height=1080,UseFrameFormatSettings=0,TopLeftRed=.914,TopLeftGreen=.255,TopLeftBlue=.369,TopLeftAlpha=.055)
    circle=node('EllipseMask','SoftCornerShape',-2,2)
    vals(circle,Center={1:1.04,2:.03},Width=.72,Height=1.28,SoftEdge=.05)
    connect(wash,'EffectMask',circle)
    base=merge('SubtleBrandBackground',bg,wash,2,0)
    logo=node('Loader','OriginalDevoteamLogo',0,4)
    vals(logo,Clip=r'C:\Users\HELIOS NEO 16\Downloads\devoteam-logo-vector-png.png')
    lm=merge('LogoRevealAndReposition',base,logo,4,0)
    expr(lm,'Size',f'(.205+.007*{ease(0,35)})*(1-.5*{smooth(60,112)})')
    expr(lm,'Center',f'Point(.5,.5+.255*{smooth(60,112)})')
    expr(lm,'Blend',ease(0,24))
    title=node('TextPlus','CareerManagersMorning',4,3)
    vals(title,StyledText='Career Managers\nMorning',Font='Segoe UI',Style='Bold',Size=.083,Red1=.235,Green1=.231,Blue1=.224,Alpha1=1,Center={1:.5,2:.493})
    expr(title,'Center',f'Point(.5,.465+.028*{ease(83,133)})')
    tm=merge('TitleReveal',lm,title,6,0); expr(tm,'Blend',ease(83,119))
    line=node('Background','PinkAccent',6,5)
    vals(line,Width=1920,Height=1080,UseFrameFormatSettings=0,TopLeftRed=.914,TopLeftGreen=.255,TopLeftBlue=.369,TopLeftAlpha=1)
    mask=node('RectangleMask','AccentDrawOn',4,5)
    vals(mask,Center={1:.5,2:.354},Height=.003)
    expr(mask,'Width',f'.064*{ease(110,154)}'); connect(line,'EffectMask',mask)
    am=merge('AccentReveal',tm,line,8,0)
    subtitle=node('TextPlus','LeadWithImpact',8,3)
    vals(subtitle,StyledText='Lead with impact',Font='Segoe UI',Style='Regular',Size=.032,Red1=.40,Green1=.39,Blue1=.38,Alpha1=1)
    expr(subtitle,'Center',f'Point(.5,.275+.014*{ease(119,158)})')
    final=merge('SubtitleReveal',am,subtitle,10,0); expr(final,'Blend',ease(119,151))
    out=c.FindTool('MediaOut1') or node('MediaOut','MediaOut1',12,0); connect(out,'Input',final)
    c.SetPrefs({'Comp.FrameFormat.Width':1920,'Comp.FrameFormat.Height':1080})
    for n in [bg,wash,line]:
        n.SetInput('UseFrameFormatSettings',0)
        n.SetInput('Width',1920)
        n.SetInput('Height',1080)
    c.SetAttrs({'COMPN_RenderStart':0,'COMPN_RenderEnd':249})
finally:
    c.EndUndo(True); c.Unlock()
assert item.ExportFusionComp(str(OUT/'Career-Managers-Morning.comp'),1),'Export failed'
t.SetCurrentTimecode('01:00:03:30'); r.OpenPage('edit'); assert pm.SaveProject()
report=dict(project=p.GetName(),timeline=t.GetName(),timeline_id=t.GetUniqueId(),fps=50,duration=5,frames=250,logo_source=r'C:\Users\HELIOS NEO 16\Downloads\devoteam-logo-vector-png.png',composition=str(OUT/'Career-Managers-Morning.comp'),previous_timeline=previous.GetName() if previous else None)
(OUT/'intro.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2),flush=True)
print('Formats',p.GetRenderFormats(),flush=True)
print('MP4 codecs',p.GetRenderCodecs('mp4'),flush=True)

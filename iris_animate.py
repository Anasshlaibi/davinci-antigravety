import subprocess,json,math,wave,struct,datetime
exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 151'
out=Path('iris-review').resolve();out.mkdir(exist_ok=True)
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
assert r.GetProjectManager().SaveProject()
assert r.GetProjectManager().ExportProject(p.GetName(),str(out/f'Before-animation-{stamp}.drp'))
original=t; t=original.DuplicateTimeline('Iris - Black Friday - Animated');assert t
assert p.SetCurrentTimeline(t)
fps=50;duration=t.GetEndFrame()-t.GetStartFrame();base=t.GetStartFrame()
carrier=out/'Animation-carrier.mp4'
subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=black:s=1080x1920:r=50','-frames:v',str(duration),'-c:v','libx264','-preset','ultrafast','-crf','30','-threads','4',str(carrier)],check=True)
mp=p.GetMediaPool();media=mp.ImportMedia([str(carrier)])[0]
assert t.AddTrack('video')
tr=t.GetTrackCount('video');t.SetTrackName('video',tr,'IRIS / kinetic offer graphics')
item=mp.AppendToTimeline([dict(mediaPoolItem=media,startFrame=0,endFrame=duration-1,recordFrame=base,mediaType=1,trackIndex=tr)])[0]
c=item.AddFusionComp();assert c
c.Lock();c.StartUndo('Iris scripted offer animation')
orange=(1,.55,.055);white=(1,1,1);dark=(.018,.022,.028)
def node(kind,name,**kw):
 n=c.AddTool(kind);n.SetAttrs({'TOOLS_Name':name})
 for k,v in kw.items():n.SetInput(k,v)
 return n
def bg(name,color=dark,alpha=1):return node('Background',name,UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftRed=color[0],TopLeftGreen=color[1],TopLeftBlue=color[2],TopLeftAlpha=alpha)
def merge(name,b,f):
 n=node('Merge',name);n.ConnectInput('Background',b);n.ConnectInput('Foreground',f);return n
def txt(name,word,size,y,col=white):return node('TextPlus',name,UseFrameFormatSettings=0,Width=1080,Height=1920,StyledText=word,Font='Arial',Style='Bold',Size=size,Center={1:.5,2:y},Red1=col[0],Green1=col[1],Blue1=col[2],Alpha1=1)
def rect(name,x,y,w,h,color=dark,alpha=.85,radius=.03):
 b=bg(name+'Ink',color,alpha);m=node('RectangleMask',name+'Shape',Center={1:x,2:y},Width=w,Height=h,CornerRadius=radius)
 b.ConnectInput('EffectMask',m);return b
def ease(a,b):
 q=f'min(max((time-{a})/{max(b-a,1)},0),1)';return f'(1-(1-{q})^3)'
final=bg('Transparent',(0,0,0),0)
events=[]
def event(name,st,en,heading,sub='',size=.085,y=.82,color=white,width=.84):
 global final
 card=rect(name+'Panel',.5,y-.022,width,.14 if sub else .105)
 card=merge(name+'TitleLayer',card,txt(name+'Title',heading,size,y,color))
 if sub:card=merge(name+'SubLayer',card,txt(name+'Sub',sub,.031,y-.054))
 card=merge(name+'AccentLayer',card,rect(name+'Accent',.5,y+.056,.09,.003,orange,1,.001))
 a=round(st*fps);b=round(en*fps);m=merge(name+'Animation',final,card)
 m.Blend.SetExpression(f'{ease(a,a+9)}*(1-{ease(b-8,b)})')
 m.Center.SetExpression(f'Point(.5,.478+.022*{ease(a,a+15)})')
 final=m;events.append(dict(name=name,start=st,end=en,title=heading,subtitle=sub))
 return m
try:
 c.SetPrefs({'Comp.FrameFormat.Width':1080,'Comp.FrameFormat.Height':1920,'Comp.FrameFormat.Rate':50})
 event('Hook',.08,3.35,'BLACK FRIDAY','24H • ZHAM • STRESS ?',.083,.83,width=.85)
 event('Month',3.5,6.9,'TOUT NOVEMBRE','CHEZ IRIS.MA',.072,.83,orange)
 event('ThirtyDays',7.05,9.8,'30 JOURS','COMPLETS !',.13,.82,orange,.78)
 event('Calendar',10.12,12.8,'01 — 30 NOVEMBRE','KOLCHI STAFED',.068,.83)
 event('Fridays',13.0,16.1,'CHAQUE VENDREDI','RENDEZ-VOUS SPÉCIAL',.066,.83,orange)
 event('Flash',16.38,20.6,'VENTES FLASH','SÉLECTION DE PRODUITS',.085,.83,orange)
 event('Prices',18.0,20.6,'PRIX IMBATTABLES','',.046,.18,white,.72)
 event('Gifts',20.92,24.65,'CADEAUX','DU 15 AU 30 NOVEMBRE',.10,.83,orange)
 event('FinalCTA',24.95,28.18,'IRIS.MA',"L’AFFAIRE DIAL BSEH",.095,.19,orange,.82)
 c.FindTool('MediaOut1').ConnectInput('Input',final)
finally:c.EndUndo(True);c.Unlock()
path=str(out/'Iris-Black-Friday-Editable.comp');assert item.ExportFusionComp(path,1)
assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
for e in events:t.AddMarker(round(e['start']*fps),'Yellow',e['title'],e['subtitle'],max(1,round((e['end']-e['start'])*fps)))
(out/'animation-events.json').write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding='utf8')
assert r.GetProjectManager().SaveProject();r.OpenPage('color');t.SetCurrentTimecode('01:00:08:00')
print('SAVED',t.GetName(),'frames',duration,'overlay',item.GetDuration(),'nodes',len(c.GetToolList(False)),flush=True)

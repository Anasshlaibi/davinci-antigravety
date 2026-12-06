exec(open('inspect_smile.py').read().split('report=')[0])
import subprocess
out=Path(__file__).parent.resolve()/'lwi-revision'
assert p.GetName()=='Untitled Project 143'
assert t.GetName()=='Timeline 1'
assert not p.IsRenderingInProgress()
original=t
data=json.loads(Path('smile-inspect.json').read_text())
shots=data['tracks'][0]['items'][1:-1]
subprocess.run(['ffmpeg','-v','error','-y','-ss','159.02','-i',str(out/'Original-preserved.mp4'),'-t','4','-an','-vf','fade=t=out:st=3.65:d=0.35','-c:v','libx264','-preset','fast','-crf','18',str(out/'Thank-You-4s.mp4')],check=True)
mp=p.GetMediaPool()
media={name:mp.ImportMedia([str(out/name)])[0] for name in ['Original-preserved.mp4','WHY.mp4','IMPACT.mp4','Thank-You-4s.mp4','Music-58s.wav']}
t=mp.CreateEmptyTimeline('Lead With Impact - Story Revision - 58s');assert t
assert p.SetCurrentTimeline(t)
for k,v in dict(useCustomSettings='1',timelineResolutionWidth='1920',timelineResolutionHeight='1080',timelineFrameRate='50').items(): t.SetSetting(k,v)
base=t.GetStartFrame()
def add(name,src,dur,pos,track=1,kind=1):
 result=mp.AppendToTimeline([dict(mediaPoolItem=media[name],startFrame=src,endFrame=src+dur,mediaType=kind,trackIndex=track,recordFrame=base+pos)])
 assert result,(name,src,dur,pos)
 item=result[0];assert item.GetDuration()==dur,(item.GetDuration(),dur)
 return item
add('Original-preserved.mp4',0,250,0)
add('WHY.mp4',0,300,250)
chapters=[('CONNECT','Bringing our Career Managers together.',550,[(0,110),(10,85),(12,60),(16,60),(17,100),(18,60),(62,75)]),('GROW','Developing leadership, feedback & coaching skills.',1100,[(59,112),(60,50),(44,50),(47,80),(71,60),(72,90),(81,40),(93,69),(97,99)]),('INSPIRE','Building stronger teams through people-centric leadership.',1750,[(30,73),(50,81),(57,59),(58,59),(76,89),(77,67),(86,61),(98,111)])]
for title,body,pos,selection in chapters:
 cursor=pos
 for idx,dur in selection:
  s=shots[idx];assert dur<=s['duration']
  add('Original-preserved.mp4',s['start']-180000,dur,cursor);cursor+=dur
 print(title,pos,cursor,flush=True)
add('IMPACT.mp4',0,350,2350)
add('Thank-You-4s.mp4',0,200,2700)
add('Music-58s.wav',0,2900,0,kind=2)
assert t.AddTrack('video')
for title,body,pos,selection in chapters:
 dur=sum(n for _,n in selection)
 item=add('Original-preserved.mp4',0,dur,pos,track=2)
 c=item.AddFusionComp();assert c
 c.Lock();c.StartUndo('Branded story chapter caption')
 try:
  c.SetPrefs({'Comp.FrameFormat.Width':1920,'Comp.FrameFormat.Height':1080})
  def node(kind,name,**values):
   n=c.AddTool(kind);n.SetAttrs({'TOOLS_Name':name})
   for k,v in values.items():n.SetInput(k,v)
   return n
  def bg(name,alpha):
   n=node('Background',name,UseFrameFormatSettings=0,Width=1920,Height=1080,TopLeftRed=17/255,TopLeftGreen=29/255,TopLeftBlue=53/255,TopLeftAlpha=alpha);return n
  transparent=bg('Transparent',0);panel=bg('NavyPanel',.92)
  mask=node('RectangleMask','LowerThird',Center={1:.5,2:.135},Width=1,Height=.23)
  panel.ConnectInput('EffectMask',mask)
  final=node('Merge','Panel');final.ConnectInput('Background',transparent);final.ConnectInput('Foreground',panel)
  for name,text,size,y,color in [('Heading',title,.042,.176,(.95,.25,.39)),('Message',body,.0255,.099,(1,1,1))]:
   n=node('TextPlus',name,UseFrameFormatSettings=0,Width=1920,Height=1080,StyledText=text,Font='Segoe UI',Style='Bold' if name=='Heading' else 'Regular',Size=size,Red1=color[0],Green1=color[1],Blue1=color[2],Alpha1=1,Center={1:.5,2:y})
   m=node('Merge',name+'Merge');m.ConnectInput('Background',final);m.ConnectInput('Foreground',n);final=m
  reveal=node('Merge','CaptionAnimation');reveal.ConnectInput('Background',transparent);reveal.ConnectInput('Foreground',final)
  reveal.Blend.SetExpression('min(max(time/15,0),1)*(1-min(max((time-365)/20,0),1))')
  reveal.Center.SetExpression('Point(.5,.485+.015*(1-(1-min(max(time/25,0),1))^3))')
  c.FindTool('MediaOut1').ConnectInput('Input',reveal)
  c.SetAttrs({'COMPN_RenderStart':0,'COMPN_RenderEnd':dur-1})
 finally:c.EndUndo(True);c.Unlock()
 path=str(out/(title+'.comp'));assert item.ExportFusionComp(path,1)
 assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
 t.AddMarker(pos,'Pink',title,body,dur)
for pos,name,dur in [(0,'OPENING',250),(250,'WHY',300),(2350,'IMPACT',350),(2700,'THANK YOU',200)]:t.AddMarker(pos,'Blue',name,'',dur)
assert t.GetEndFrame()-base==2900
assert original.GetEndFrame()==188358
pm=r.GetProjectManager();assert pm.SaveProject()
t.SetCurrentTimecode('01:00:14:00');r.OpenPage('edit')
print('Built and saved 58-second story revision; original timeline intact.',flush=True)

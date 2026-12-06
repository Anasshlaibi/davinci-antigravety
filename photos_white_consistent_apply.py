exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='photos' and t.GetName()=='Town Team - Your Previous Edit - Working Copy'
assert not p.IsRenderingInProgress()
out=Path('photos-fashion/white-consistent').resolve();mp=p.GetMediaPool();working=t
backups=[p.GetTimelineByIndex(j) for j in range(1,p.GetTimelineCount()+1) if p.GetTimelineByIndex(j).GetName()=='Town Team - Working Copy - Before White Frame Update']
if not backups:backup=t.DuplicateTimeline('Town Team - Working Copy - Before White Frame Update');assert backup
assert p.SetCurrentTimeline(working)
def snapshot():return [(kind,tr,i.GetName(),i.GetStart(),i.GetEnd(),i.GetLeftOffset()) for kind in ['audio'] for tr in range(1,t.GetTrackCount(kind)+1) for i in t.GetItemListInTrack(kind,tr)]
audio_before=snapshot();items=t.GetItemListInTrack('video',1)
first=next(i for i in items if i.GetStart()==t.GetStartFrame()+75);second=next(i for i in items if i.GetStart()==t.GetStartFrame()+85)
for item,n in [(first,4741),(second,4747)]:
 if item.GetName()==f'White-Profile-{n}.mp4':continue
 before=item.GetStart(),item.GetEnd();media=mp.ImportMedia([str(out/f'White-Profile-{n}.mp4')])[0]
 assert item.AddTake(media,0,item.GetDuration());assert item.SelectTakeByIndex(item.GetTakesCount());assert item.FinalizeTake();assert (item.GetStart(),item.GetEnd())==before
def node(c,kind,name,**kw):
 n=c.AddTool(kind);n.SetAttrs({'TOOLS_Name':name})
 for key,value in kw.items():n.SetInput(key,value)
 return n
def merge(c,name,bg,fg,mask=None):
 n=node(c,'Merge',name);n.ConnectInput('Background',bg);n.ConnectInput('Foreground',fg)
 if mask:n.ConnectInput('EffectMask',mask)
 return n
count=0
for item in items:
 name=item.GetName()
 if name.startswith(('PAT_','Select-','White-Profile-')) or name=='White-Editorial-Contact-Sheet.mp4':continue
 c=item.GetFusionCompByIndex(item.GetFusionCompCount()) if item.GetFusionCompCount() else item.AddFusionComp();assert c
 output=c.FindTool('MediaOut1');source=output.Input.GetConnectedOutput().GetTool();assert source
 props=item.GetProperty();resolution=item.GetMediaPoolItem().GetClipProperty('Resolution');width,height=[int(s.strip()) for s in resolution.split('x')]
 c.Lock();c.StartUndo('Consistent white printed-photo frame')
 try:
  c.SetPrefs({'Comp.FrameFormat.Width':1080,'Comp.FrameFormat.Height':1920})
  if abs(props['ZoomX']-1)>.001:
   transform=node(c,'Transform','PreserveYourPhotoCrop',Size=props['ZoomX']);transform.ConnectInput('Input',source);source=transform
  resized=c.FindTool('PhotoInWhiteFrame') or node(c,'BetterResize','PhotoInWhiteFrame')
  for key,value in dict(UseFrameFormatSettings=0,KeepAspect=0,Width=round(1600*width/height),Height=1600).items():resized.SetInput(key,value)
  resized.ConnectInput('Input',source)
  canvas=node(c,'Background','PaperBackground',UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftRed=245/255,TopLeftGreen=243/255,TopLeftBlue=239/255,TopLeftAlpha=1)
  shadow=node(c,'Background','PrintShadow',UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftRed=0,TopLeftGreen=0,TopLeftBlue=0,TopLeftAlpha=.10)
  shadowmask=node(c,'RectangleMask','ShadowBounds',Center={1:.506,2:.494},Width=948/1080,Height=1648/1920,SoftEdge=.003)
  shadow.ConnectInput('EffectMask',shadowmask);final=merge(c,'ShadowOnPaper',canvas,shadow)
  frame=node(c,'Background','WhitePhotoBorder',UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftRed=1,TopLeftGreen=1,TopLeftBlue=1,TopLeftAlpha=1)
  framemask=node(c,'RectangleMask','PrintBounds',Center={1:.5,2:.5},Width=944/1080,Height=1644/1920)
  frame.ConnectInput('EffectMask',framemask);final=merge(c,'BorderOnPaper',final,frame)
  image_mask=node(c,'RectangleMask','PhotoWindow',Center={1:.5,2:.5},Width=900/1080,Height=1600/1920)
  final=merge(c,'PhotoOnPrint',final,resized,image_mask)
  label=node(c,'TextPlus','PrintFooter',UseFrameFormatSettings=0,Width=1080,Height=1920,StyledText='TOWN TEAM   /   AFTER HOURS',Font='Arial',Style='Regular',Size=.018,Center={1:.5,2:.035},Red1=.08,Green1=.08,Blue1=.08,Alpha1=1)
  final=merge(c,'FooterOnPaper',final,label);output.ConnectInput('Input',final)
 finally:c.EndUndo(True);c.Unlock()
 item.SetProperty('ZoomX',1);item.SetProperty('ZoomY',1)
 path=str(out/f'White-Frame-{item.GetStart()}.comp');assert item.ExportFusionComp(path,item.GetFusionCompCount())
 assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1]);count+=1
assert audio_before==snapshot()
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')
print('Updated first two photos and',count,'white photo frames; audio/timing preserved',flush=True)

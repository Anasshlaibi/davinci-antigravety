exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 145' and t.GetName()=='Secret Meeting - White Friday Reveal - Vertical'
out=Path('parking-finish').resolve()
for item in t.GetItemListInTrack('video',1):
 for name in list(item.GetFusionCompNameList() or []):
  c=item.GetFusionCompByName(name)
  if c and c.FindTool('GreyishLook'):
   c.FindTool('MediaOut1').ConnectInput('Input',c.FindTool('MediaIn1'))
   path=str(out/f'Unmodified-source-{item.GetStart()}.comp')
   assert item.ExportFusionComp(path,1)
   assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
offer=t.GetItemListInTrack('video',2)[1];c=offer.AddFusionComp();assert c
def ease(a,b):return f'(1-(1-min(max((time-{a})/{b-a},0),1))^3)'
c.Lock()
try:
 c.SetPrefs({'Comp.FrameFormat.Width':1080,'Comp.FrameFormat.Height':1920})
 def node(kind,name,**kw):
  n=c.AddTool(kind);n.SetAttrs({'TOOLS_Name':name})
  for k,v in kw.items():n.SetInput(k,v)
  return n
 def background(name,color):return node('Background',name,UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftRed=color,TopLeftGreen=color,TopLeftBlue=color,TopLeftAlpha=1)
 def merge(name,bg,fg):
  n=node('Merge',name);n.ConnectInput('Background',bg);n.ConnectInput('Foreground',fg);return n
 def text(name,word,size,y,color):return node('TextPlus',name,UseFrameFormatSettings=0,Width=1080,Height=1920,StyledText=word,Font='Arial',Style='Bold',Size=size,Center={1:.5,2:y},Red1=color,Green1=color,Blue1=color,Alpha1=1)
 canvas=background('FullFrameBlack',.012)
 black=text('BlackWord','BLACK',.205,.60,.98)
 friday=text('FridayWord','FRIDAY',.195,.465,.98)
 final=merge('OriginalBlack',canvas,black);final=merge('FridayStays',final,friday)
 ink=background('WhiteReplacement',.98)
 mask=node('RectangleMask','CoverBlack',Height=.13,CornerRadius=.015)
 progress=ease(36,66)
 mask.Width.SetExpression(f'.85*{progress}');mask.Center.SetExpression(f'Point(.075+.425*{progress},.60)')
 ink.ConnectInput('EffectMask',mask)
 final=merge('WhiteWipe',final,ink)
 white=text('WhiteWord','WHITE',.205,.60,.012)
 whiteMerge=merge('RevealWhiteWord',final,white);whiteMerge.ConnectInput('EffectMask',mask);final=whiteMerge
 for name,word,size,y,a,b in [('Soon','9ARIBAN',.070,.285,78,100),('Stay','STAY TUNED',.040,.225,90,112)]:
  n=text(name,word,size,y,.86)
  m=merge(name+'Entrance',final,n);m.Blend.SetExpression(ease(a,b));m.Center.SetExpression(f'Point(.5,.49+.01*{ease(a,b)})');final=m
 n=merge('OpeningEase',canvas,final);n.Blend.SetExpression(ease(0,12));final=n
 c.FindTool('MediaOut1').ConnectInput('Input',final)
finally:c.Unlock()
path=str(out/'White-Friday-Replacement-Reveal.comp');assert offer.ExportFusionComp(path,offer.GetFusionCompCount())
assert offer.ImportFusionComp(path);assert offer.LoadFusionCompByName(offer.GetFusionCompNameList()[-1])
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')

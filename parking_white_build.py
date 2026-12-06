exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 145' and t.GetName()=='Secret Meeting - White Friday Teaser'
out=Path('parking-finish').resolve();base=t.GetStartFrame()
for idx,item in enumerate(t.GetItemListInTrack('video',1)):
 if item.GetEnd()<=base+206:continue
 c=item.GetFusionCompByIndex(1) if item.GetFusionCompCount() else item.AddFusionComp()
 c.Lock()
 try:
  n=c.FindTool('GreyishLook') or c.AddTool('ColorCorrector');n.SetAttrs({'TOOLS_Name':'GreyishLook'})
  if item.GetStart()<base+206:n.Saturation1.SetExpression(f'iif(time<{base+206-item.GetStart()},1,0.32)')
  else:n.SetInput('Saturation1',.32)
  n.ConnectInput('Input',c.FindTool('MediaIn1'));c.FindTool('MediaOut1').ConnectInput('Input',n)
 finally:c.Unlock()
 path=str(out/f'White-Friday-Grey-{idx}.comp');assert item.ExportFusionComp(path,1)
 assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
offer=t.GetItemListInTrack('video',2)[1];c=offer.GetFusionCompByIndex(1)
assert offer.ExportFusionComp(str(out/'Before-White-Friday-Card.comp'),1)
def ease(a,b):return f'(1-(1-min(max((time-{a})/{b-a},0),1))^3)'
c.Lock();c.StartUndo('White Friday teaser replaces discount')
try:
 def node(kind,name,**kw):
  n=c.AddTool(kind);n.SetAttrs({'TOOLS_Name':name})
  for k,v in kw.items():n.SetInput(k,v)
  return n
 canvas=node('Background','TeaserPaper',UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftRed=.88,TopLeftGreen=.88,TopLeftBlue=.87,TopLeftAlpha=1)
 final=canvas
 for name,text,size,y,start,end in [('Black','BLACK',.105,.71,0,15),('White','WHITE',.185,.565,15,35),('Friday','FRIDAY',.185,.455,22,42),('Soon','9ARIBAN',.072,.30,38,58),('StayTuned','STAY TUNED',.043,.235,48,68)]:
  n=node('TextPlus','Teaser'+name,UseFrameFormatSettings=0,Width=1080,Height=1920,StyledText=text,Font='Arial',Style='Bold',Size=size,Center={1:.5,2:y},Red1=.07,Green1=.07,Blue1=.07,Alpha1=1)
  m=node('Merge','Teaser'+name+'Reveal');m.ConnectInput('Background',final);m.ConnectInput('Foreground',n)
  m.Blend.SetExpression(ease(start,end));m.Center.SetExpression(f'Point(.5,.49+.01*{ease(start,end+5)})');final=m
 strike=node('Background','TeaserStrikeInk',UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftRed=.16,TopLeftGreen=.16,TopLeftBlue=.16,TopLeftAlpha=1)
 mask=node('RectangleMask','TeaserStrikeDraw',Center={1:.5,2:.71},Height=.006,Angle=-6)
 mask.Width.SetExpression(f'.43*{ease(10,32)}');strike.ConnectInput('EffectMask',mask)
 m=node('Merge','TeaserStrike');m.ConnectInput('Background',final);m.ConnectInput('Foreground',strike);final=m
 black=node('Background','TeaserEndBlack',UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftRed=0,TopLeftGreen=0,TopLeftBlue=0,TopLeftAlpha=1)
 fade=node('Merge','TeaserEndFade');fade.ConnectInput('Background',final);fade.ConnectInput('Foreground',black)
 fade.Blend.SetExpression(f'min(max((time-{offer.GetDuration()-13})/12,0),1)')
 c.FindTool('MediaOut1').ConnectInput('Input',fade)
finally:c.EndUndo(True);c.Unlock()
path=str(out/'White-Friday-Teaser.comp');assert offer.ExportFusionComp(path,1)
assert offer.ImportFusionComp(path);assert offer.LoadFusionCompByName(offer.GetFusionCompNameList()[-1])
t.AddMarker(206,'Blue','Grey-ish look begins','Reduced saturation; original grade preserved',1)
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')
print('Saved White Friday teaser',flush=True)

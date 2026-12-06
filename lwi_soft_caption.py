exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 143'
assert t.GetName()=='Lead With Impact - Story Revision - 58s'
assert not p.IsRenderingInProgress()
out=Path('lwi-revision').resolve()
items=t.GetItemListInTrack('video',2);assert len(items)==3
def smooth(a,b):
 q=f'min(max((time-{a})/{b-a},0),1)'
 return f'({q}^2*(3-2*{q}))'
for i,item in enumerate(items):
 c=item.GetFusionCompByIndex(item.GetFusionCompCount());assert c
 assert item.ExportFusionComp(str(out/f'Caption-before-soft-{i}.comp'),item.GetFusionCompCount())
 c.Lock()
 try:
  for key in ['TopLeftRed','TopLeftGreen','TopLeftBlue','TopLeftAlpha']:c.FindTool('Transparent').SetInput(key,0)
  mask=c.FindTool('LowerThird')
  for key,value in dict(Center={1:.5,2:.14},Width=[.52,.65,.77][i],Height=.15,CornerRadius=.065,SoftEdge=.0015).items():mask.SetInput(key,value)
  c.FindTool('NavyPanel').SetInput('TopLeftAlpha',.73)
  c.FindTool('Heading').SetInput('Size',.043)
  c.FindTool('Heading').SetInput('Center',{1:.5,2:.17})
  c.FindTool('Message').SetInput('Size',.032)
  c.FindTool('Message').SetInput('Center',{1:.5,2:.115})
  reveal=c.FindTool('CaptionAnimation')
  reveal.Blend.SetExpression(f'{smooth(0,28)}*(1-{smooth(355,390)})')
  reveal.Center.SetExpression(f'Point(.5,.49+.01*{smooth(0,35)})')
 finally:c.Unlock()
 path=str(out/f'Caption-soft-{i}.comp');assert item.ExportFusionComp(path,item.GetFusionCompCount())
 assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
assert r.GetProjectManager().SaveProject()
r.OpenPage('edit')

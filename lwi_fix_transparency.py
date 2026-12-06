exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 143'
assert t.GetName()=='Lead With Impact - Story Revision - 58s'
assert not p.IsRenderingInProgress()
out=Path('lwi-revision').resolve()
items=t.GetItemListInTrack('video',2)
assert len(items)==3
for i,item in enumerate(items):
 c=item.GetFusionCompByIndex(item.GetFusionCompCount());assert c
 transparent=c.FindTool('Transparent');assert transparent
 assert item.ExportFusionComp(str(out/f'Caption-before-alpha-fix-{i}.comp'),item.GetFusionCompCount())
 c.Lock()
 try:
  for key in ['TopLeftRed','TopLeftGreen','TopLeftBlue','TopLeftAlpha']:transparent.SetInput(key,0)
 finally:c.Unlock()
 path=str(out/f'Caption-clean-alpha-{i}.comp')
 assert item.ExportFusionComp(path,item.GetFusionCompCount())
 assert item.ImportFusionComp(path)
 assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
 print('Fixed transparent RGB',i,item.GetStart(),item.GetEnd(),flush=True)
assert r.GetProjectManager().SaveProject()
print('Duration', (t.GetEndFrame()-t.GetStartFrame())/50)
r.OpenPage('edit')

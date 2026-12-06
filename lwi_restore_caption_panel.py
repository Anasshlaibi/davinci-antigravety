exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 143'
assert t.GetName()=='Lead With Impact - Story Revision - 58s'
assert not p.IsRenderingInProgress()
out=Path('lwi-revision').resolve()
items=t.GetItemListInTrack('video',2)
assert len(items)==3
for i,item in enumerate(items):
 c=item.GetFusionCompByIndex(item.GetFusionCompCount());assert c
 assert c.FindTool('Panel') and c.FindTool('Transparent')
 assert item.ExportFusionComp(str(out/f'Caption-before-panel-restored-{i}.comp'),item.GetFusionCompCount())
 c.Lock()
 try:
  for key in ['TopLeftRed','TopLeftGreen','TopLeftBlue','TopLeftAlpha']:
   c.FindTool('Transparent').SetInput(key,0)
  c.FindTool('Panel').SetInput('Blend',1)
 finally:c.Unlock()
 path=str(out/f'Caption-navy-clean-alpha-{i}.comp')
 assert item.ExportFusionComp(path,item.GetFusionCompCount())
 assert item.ImportFusionComp(path)
 assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
 print('Restored animated caption panel',i,flush=True)
assert r.GetProjectManager().SaveProject()
r.OpenPage('edit')

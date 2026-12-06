exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 143'
assert t.GetName()=='Lead With Impact - Story Revision - 58s'
assert not p.IsRenderingInProgress()
out=Path('lwi-revision').resolve()
items=t.GetItemListInTrack('video',2)
assert len(items)==3
for i,item in enumerate(items):
 c=item.GetFusionCompByIndex(item.GetFusionCompCount());assert c
 assert c.FindTool('NavyPanel') and c.FindTool('Panel')
 assert item.ExportFusionComp(str(out/f'Caption-before-panel-removal-{i}.comp'),item.GetFusionCompCount())
 c.Lock()
 try:
  c.FindTool('Panel').SetInput('Blend',0)
 finally:c.Unlock()
 path=str(out/f'Caption-text-only-{i}.comp')
 assert item.ExportFusionComp(path,item.GetFusionCompCount())
 assert item.ImportFusionComp(path)
 assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
 print('Removed panel',i,flush=True)
assert r.GetProjectManager().SaveProject()
t.SetCurrentTimecode('01:00:14:00');r.OpenPage('edit')

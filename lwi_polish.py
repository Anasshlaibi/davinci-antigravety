exec(open('inspect_smile.py').read().split('report=')[0])
assert t.GetName()=='Lead With Impact - Story Revision - 58s'
out=Path('lwi-revision').resolve()
for i,item in enumerate(t.GetItemListInTrack('video',2)):
 c=item.GetFusionCompByIndex(item.GetFusionCompCount());assert c
 c.Lock()
 try:
  c.FindTool('Heading').SetInput('Size',.057)
  c.FindTool('Message').SetInput('Size',.038)
 finally:c.Unlock()
 path=str(out/f'Caption-final-{i}.comp');assert item.ExportFusionComp(path,item.GetFusionCompCount())
 assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
assert r.GetProjectManager().SaveProject()

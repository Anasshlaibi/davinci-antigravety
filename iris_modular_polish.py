exec(open('inspect_smile.py').read().split('report=')[0])
assert t.GetName()=='Iris - Modular Animations - Refined'
out=Path('iris-review/modular').resolve()
for idx,item in enumerate(t.GetItemListInTrack('video',2)):
 c=item.GetFusionCompByIndex(item.GetFusionCompCount());c.Lock()
 try:
  for j in range(1,5):
   n=c.FindTool(f'EDIT_TEXT_{j}')
   if n:
    size=n.GetInput('Size');n.SetInput('Size',min(.225,size*1.55))
  if idx==1:c.FindTool('EDIT_TEXT_1').SetInput('Center',{1:.5,2:1-891/1280})
  if idx==7:
   move=c.AddTool('Transform');move.SetAttrs({'TOOLS_Name':'Gift_Illustration_Spacing'});move.SetInput('Center',{1:.5,2:.555});move.ConnectInput('Input',c.FindTool('MediaIn1'));c.FindTool('Illustration').ConnectInput('Foreground',move)
 finally:c.Unlock()
 path=str(out/(f'{idx+1:02} - Editable polished.comp'));assert item.ExportFusionComp(path,item.GetFusionCompCount());assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
assert r.GetProjectManager().SaveProject();print('Typography and gift spacing polished')

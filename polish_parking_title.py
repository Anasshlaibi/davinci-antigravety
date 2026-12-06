exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 145' and t.GetName()=='Secret Meeting - Final Polish - No Date'
title=t.GetItemListInTrack('video',2)[0];c=title.GetFusionCompByIndex(1);n=c.FindTool('Template')
c.Lock();c.StartUndo('Readable two-line opening caption')
try:
 n.SetInput('StyledText','POV : brand dialk\nakhiran fehmat lmarkotin')
 n.SetInput('Size',.065)
 for key in ['AngleX','CharacterAngleX','CharacterAngleZ','CharacterShearX','CharacterShearY','CharacterOffsetZ','CenterZ']:
  n.SetInput(key,0)
 n.SetInput('CharacterOffset',{1:0,2:0});n.SetInput('CharacterSpacing',1)
 title.SetProperty('Pan',0);title.SetProperty('Pitch',0);title.SetProperty('Yaw',0)
finally:c.EndUndo(True);c.Unlock()
out=Path('parking-finish').resolve();assert title.ExportFusionComp(str(out/'Parking-Opening-Title.comp'),1)
assert title.ImportFusionComp(str(out/'Parking-Opening-Title.comp'))
title.LoadFusionCompByName(title.GetFusionCompNameList()[-1]);assert r.GetProjectManager().SaveProject()

exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 145' and t.GetName()=='Secret Meeting - White Friday - Soft Grey Grade'
item=t.GetItemListInTrack('video',2)[1];c=item.GetFusionCompByIndex(item.GetFusionCompCount())
out=Path('parking-finish').resolve()
assert item.ExportFusionComp(str(out/'Before-Arabic-Soon.comp'),item.GetFusionCompCount())
n=c.FindTool('Soon');assert n
c.Lock()
try:
 n.SetInput('StyledText','قريباً')
 n.SetInput('Font','Kufam');n.SetInput('Style','Black');n.SetInput('Size',.105)
finally:c.Unlock()
path=str(out/'White-Friday-Arabic-Kufam.comp');assert item.ExportFusionComp(path,item.GetFusionCompCount())
assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
assert r.GetProjectManager().SaveProject()
print('Applied Kufam Black Arabic',flush=True)

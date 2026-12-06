exec(open('render_devoteam_outro.py').read().split("item=t.GetItemListInTrack")[0])
item=t.GetItemListInTrack('video',1)[0]
print('import',item.ImportFusionComp(str(OUT/'Devoteam-Thank-You-Outro.comp')))
print('names',item.GetFusionCompNameList())
names=item.GetFusionCompNameList();item.LoadFusionCompByName(names[-1])
pm.SaveProject()

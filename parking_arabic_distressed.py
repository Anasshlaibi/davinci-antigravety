exec(open('inspect_smile.py').read().split('report=')[0])
import random
assert p.GetName()=='Untitled Project 145' and t.GetName()=='Secret Meeting - White Friday - Soft Grey Grade'
item=t.GetItemListInTrack('video',2)[1];c=item.GetFusionCompByIndex(item.GetFusionCompCount())
out=Path('parking-finish').resolve();assert item.ExportFusionComp(str(out/'Before-Arabic-Distressed.comp'),item.GetFusionCompCount())
c.Lock();c.StartUndo('Extended distressed Arabic display lettering')
try:
 n=c.FindTool('Soon');assert n
 n.SetInput('StyledText','قرييييييييباً');n.SetInput('Size',.17)
 n.SetInput('Red1',.98);n.SetInput('Green1',.98);n.SetInput('Blue1',.98)
 final=n;rng=random.Random(28)
 for j in range(64):
  ink=c.AddTool('Background');ink.SetAttrs({'TOOLS_Name':f'ArabicWearInk{j}'})
  for k,v in dict(UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftRed=.012,TopLeftGreen=.012,TopLeftBlue=.012,TopLeftAlpha=1).items():ink.SetInput(k,v)
  mask=c.AddTool('RectangleMask');mask.SetAttrs({'TOOLS_Name':f'ArabicScratch{j}'})
  x=rng.uniform(.15,.85);y=rng.uniform(.253,.302)
  for k,v in dict(Center={1:x,2:y},Width=rng.uniform(.006,.028),Height=rng.uniform(.0006,.0016),Angle=rng.uniform(25,70),SoftEdge=.00015).items():mask.SetInput(k,v)
  ink.ConnectInput('EffectMask',mask)
  merge=c.AddTool('Merge');merge.SetAttrs({'TOOLS_Name':f'ArabicWearMerge{j}'})
  merge.ConnectInput('Background',final);merge.ConnectInput('Foreground',ink);final=merge
 c.FindTool('SoonEntrance').ConnectInput('Foreground',final)
finally:c.EndUndo(True);c.Unlock()
path=str(out/'White-Friday-Arabic-Distressed.comp');assert item.ExportFusionComp(path,item.GetFusionCompCount())
assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
assert r.GetProjectManager().SaveProject()

exec(open('render_devoteam_outro.py').read().split("t.SetCurrentTimecode")[0])
item=t.GetItemListInTrack('video',1)[0]; c=item.GetFusionCompByIndex(1)
print('item',item.GetStart(),item.GetDuration(),item.GetFusionCompCount())
print('attrs',c.GetAttrs())
for name in ['FadeToBlack','FirstLineReveal','NavyCanvas','MediaOut1']:
    n=c.FindTool(name);print(name,n.GetAttrs(),n.GetInput('Blend',150),n.GetInput('Width'))

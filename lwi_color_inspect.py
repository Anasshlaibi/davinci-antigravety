exec(open('inspect_smile.py').read().split('report=')[0])
print('CURRENT',p.GetName(),t.GetName())
print('PROJECT',json.dumps({k:v for k,v in p.GetSetting().items() if any(s in k.lower() for s in ['color','gamma','lut','tone'])},indent=2))
for ti in range(1,p.GetTimelineCount()+1):
 tl=p.GetTimelineByIndex(ti)
 if tl.GetName() not in ['Timeline 1','Lead With Impact - Story Revision - 58s']:continue
 print('TIMELINE',tl.GetName())
 print('GRAPH',tl.GetNodeGraph().GetNumNodes())
 for idx,it in enumerate(tl.GetItemListInTrack('video',1)):
  if idx not in [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14]:continue
  g=it.GetNodeGraph()
  print(idx,it.GetName(),it.GetStart(),it.GetLeftOffset(),'nodes',g.GetNumNodes(),[g.GetLUT(j) for j in range(1,g.GetNumNodes()+1)])
  if idx==3:print('MEDIA',it.GetMediaPoolItem().GetClipProperty())

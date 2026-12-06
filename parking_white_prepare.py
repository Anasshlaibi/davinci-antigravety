exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 145' and t.GetName()=='Secret Meeting - Final Polish - No Date'
t=t.DuplicateTimeline('Secret Meeting - White Friday Teaser');assert t;assert p.SetCurrentTimeline(t)
item=t.GetItemListInTrack('video',1)[3];c=item.AddFusionComp();assert c
c.Lock()
try:
 n=c.AddTool('ColorCorrector');n.SetAttrs({'TOOLS_Name':'GreyishLook'})
 print(c.GetAttrs())
 print([(i.GetAttrs().get('INPS_ID'),i.GetAttrs().get('INPS_Name')) for i in n.GetInputList().values() if any(k in str(i.GetAttrs()).lower() for k in ['saturation','gain','gamma'])])
finally:c.Unlock()

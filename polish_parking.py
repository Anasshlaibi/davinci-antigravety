exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 145' and t.GetName()=='Timeline 1'
out=Path('parking-finish').resolve()
original=t;t=original.DuplicateTimeline('Secret Meeting - Final Polish - No Date');assert t
assert p.SetCurrentTimeline(t)
title,offer=t.GetItemListInTrack('video',2)
c=offer.GetFusionCompByIndex(1)
c.Lock();c.StartUndo('No-date offer polish')
try:
 c.FindTool('Validity_Date').SetInput('StyledText','')
 assert c.FindTool('MediaOut1').ConnectInput('Input',c.FindTool('Collection'))
 c.FindTool('Offer_Headline').SetInput('StyledText','OFFRE SP\u00c9CIALE')
 c.FindTool('Up_To').SetInput('StyledText',"Jusqu'\u00e0")
 # Retain the authored entrances, retimed from ~0.6s to ~1s at 59.94 fps.
 for name in ['Hero_60_HandMatch','Hand_Reveal','Pattern_Fade','Percent_From_Right','Minus_From_Left','Collection_From_Bottom','Banner_From_Left','Headline_From_Top']:
  n=c.FindTool(name)
  for inp in n.GetInputList().values():
   ex=inp.GetExpression()
   if ex and 'time' in ex:inp.SetExpression(ex.replace('time','(time*0.65)'))
 drift=c.FindTool('Pattern_Drift')
 drift.Center.SetExpression('Point(.5+.006*sin(time/90),.5+.006*cos(time/110))')
 drift.Size.SetExpression('1.025')
finally:c.EndUndo(True);c.Unlock()
assert offer.ExportFusionComp(str(out/'Parking-Offer-No-Date.comp'),1)
# Export/import commits the node output to Resolve's timeline renderer.
assert offer.ImportFusionComp(str(out/'Parking-Offer-No-Date.comp'))
offer.LoadFusionCompByName(offer.GetFusionCompNameList()[-1])
assert r.GetProjectManager().SaveProject()
print('TITLE PROPERTIES',title.GetProperty(),flush=True)
(out/'edit.json').write_text(json.dumps(dict(project=p.GetName(),timeline=t.GetName(),id=t.GetUniqueId(),start=t.GetStartFrame(),end=t.GetEndFrame(),fps=t.GetSetting('timelineFrameRate')),indent=2))
print('Saved',t.GetName(),flush=True)

exec(open('inspect_smile.py').read().split('report=')[0])
out=Path('parking-finish').resolve();out.mkdir(exist_ok=True)
for j,item in enumerate(t.GetItemListInTrack('video',2)):
 c=item.GetFusionCompByIndex(1)
 item.ExportFusionComp(str(out/('original-'+str(j)+'.comp')),1)
 print('CLIP',j,item.GetStart(),item.GetEnd(),c.GetAttrs())
 for n in c.GetToolList(False).values():
  a=n.GetAttrs();print(a.get('TOOLS_Name'),a.get('TOOLS_RegID'),{k:n.GetInput(k) for k in ['StyledText','Font','Size','Center','Blend','TopLeftRed','TopLeftGreen','TopLeftBlue'] if n.GetInput(k) is not None})

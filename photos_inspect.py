exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='photos'
out=Path('photos-fashion').resolve();out.mkdir(exist_ok=True)
clips=[]
def walk(folder):
 for m in folder.GetClipList() or []:
  clips.append({'name':m.GetName(),'path':m.GetClipProperty('File Path'),'properties':m.GetClipProperty()})
 for f in folder.GetSubFolderList() or []:walk(f)
walk(p.GetMediaPool().GetRootFolder())
report={'project':p.GetName(),'timeline':t.GetName(),'settings':t.GetSetting(),'clips':clips,'items':[]}
for kind in ['video','audio']:
 for track in range(1,t.GetTrackCount(kind)+1):
  for i in t.GetItemListInTrack(kind,track) or []:
   report['items'].append(dict(kind=kind,track=track,name=i.GetName(),start=i.GetStart(),end=i.GetEnd(),offset=i.GetLeftOffset(),properties=i.GetProperty(),path=i.GetMediaPoolItem().GetClipProperty('File Path')))
(out/'source-inspect.json').write_text(json.dumps(report,indent=2))
print('MEDIA',len(clips));print([(x['name'],x['path']) for x in clips if not x['name'].lower().endswith(('.jpg','.jpeg'))])
print('FIRST',report['items'][0])

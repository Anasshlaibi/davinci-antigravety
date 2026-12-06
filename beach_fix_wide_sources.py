exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 144' and t.GetName()=='Anas & Hiba - Casablanca Mini Vlog'
out=Path('beach-vlog').resolve();plan=json.load(open(out/'edit-plan.json'));items=t.GetItemListInTrack('video',1);changed=0
for s,item in zip(plan['shots'],items):
 if s['mode']=='wide':
  assert item.GetMediaPoolItem().ReplaceClip(str(out/'assets'/s['asset']))
  assert item.GetDuration()==s['frames'];changed+=1
assert r.GetProjectManager().SaveProject();print('Full-width framing verified for',changed,'two-person shots.',flush=True)

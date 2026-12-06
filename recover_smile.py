exec(open('render_smile_finish.py').read().split("r=d.scriptapp")[0])
r=d.scriptapp('Resolve');assert r
pm=r.GetProjectManager();p=pm.GetCurrentProject()
if not p or p.GetName()!='smile':p=pm.LoadProject('smile')
assert p
for i in range(1,p.GetTimelineCount()+1):
 t=p.GetTimelineByIndex(i)
 if t.GetName()=='SMILE - Photo Impact Finish':
  assert p.SetCurrentTimeline(t);print('Recovered saved edit',flush=True);break
else:raise RuntimeError('Saved timeline not found')
r.OpenPage('edit')

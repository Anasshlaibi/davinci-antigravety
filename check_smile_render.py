exec(open('render_smile_finish.py').read().split('assert not p.IsRenderingInProgress()')[0])
print(p.GetName(),t.GetName(),p.IsRenderingInProgress(),r.GetCurrentPage(),p.GetCurrentRenderMode(),flush=True)
print('save',pm.SaveProject(),flush=True)
print('page',r.OpenPage('deliver'),flush=True)

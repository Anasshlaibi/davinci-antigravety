exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='photos' and t.GetName()=='Town Team - After Hours Photo Session - 24s'
out=Path('photos-fashion').resolve();items=t.GetItemListInTrack('video',1)
def commit(item,c,name):
 path=str(out/(name+'.comp'));assert item.ExportFusionComp(path,item.GetFusionCompCount())
 assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
def node(c,kind,name,**kw):
 n=c.AddTool(kind);n.SetAttrs({'TOOLS_Name':name})
 for k,v in kw.items():n.SetInput(k,v)
 return n
grid=next(i for i in items if i.GetName()=='Contact-Sheet.mp4');c=grid.AddFusionComp();assert c
c.Lock()
try:
 canvas=node(c,'Background','BlackContactCanvas',UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftRed=.008,TopLeftGreen=.008,TopLeftBlue=.008,TopLeftAlpha=1)
 final=canvas
 for j,(x,y) in enumerate([(.25,.75),(.75,.75),(.25,.25),(.75,.25)]):
  mask=node(c,'RectangleMask',f'Panel{j}Mask',Center={1:x,2:y},Width=.5,Height=.5)
  m=node(c,'Merge',f'Panel{j}Reveal');m.ConnectInput('Background',final);m.ConnectInput('Foreground',c.FindTool('MediaIn1'));m.ConnectInput('EffectMask',mask)
  m.Blend.SetExpression(f'min(max((time-{j*4})/4,0),1)');final=m
 c.FindTool('MediaOut1').ConnectInput('Input',final)
finally:c.Unlock()
commit(grid,c,'Animated-Contact-Sheet')
first=next(i for i in items if i.GetStart()==t.GetStartFrame()+90);c=first.AddFusionComp();assert c
c.Lock()
try:
 white=node(c,'Background','ShutterFlash',UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftRed=1,TopLeftGreen=1,TopLeftBlue=1,TopLeftAlpha=1)
 m=node(c,'Merge','ShutterExposure');m.ConnectInput('Background',c.FindTool('MediaIn1'));m.ConnectInput('Foreground',white)
 m.Blend.SetExpression('.35*max(1-time/2,0)');c.FindTool('MediaOut1').ConnectInput('Input',m)
finally:c.Unlock()
commit(first,c,'First-Shutter-Exposure')
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')
print('Contact sheet staggered and first shutter exposure polished',flush=True)

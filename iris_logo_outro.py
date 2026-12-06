import datetime
exec(open('inspect_smile.py').read().split('report=')[0])
from PIL import Image
assert p.GetName()=='Untitled Project 151' and t.GetName()=='Iris - Modular Animations - Refined'
assert not p.IsRenderingInProgress()
out=Path('iris-review/logo-outro').resolve();out.mkdir(exist_ok=True)
assert r.GetProjectManager().SaveProject()
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
assert r.GetProjectManager().ExportProject(p.GetName(),str(out/f'Before-Logo-Outro-{stamp}.drp'))
# Lossless format conversion of the supplied high-resolution logo artwork.
logo=out/'Iris-Official-Logo.png';Image.open(r'C:\Users\HELIOS NEO 16\Downloads\og-default.webp').save(logo)
base=t.GetStartFrame();last=t.GetItemListInTrack('video',2)[-1]
assert last.GetName()=='09 Final Website.mov'
c=last.GetFusionCompByIndex(last.GetFusionCompCount());assert last.ExportFusionComp(str(out/'Previous-Final-Title.comp'),last.GetFusionCompCount())
c.Lock()
try:
 c.FindTool('EDIT_TEXT_3').SetInput('StyledText','')
 c.FindTool('Entry_Exit').Blend.SetExpression('min(max(time/12,0),1)*min(max((64-time)/10,0),1)')
finally:c.Unlock()
setting=str(out/'Closing-Line-Then-Logo.comp');assert last.ExportFusionComp(setting,last.GetFusionCompCount())
mp=p.GetMediaPool();media=last.GetMediaPoolItem();source=last.GetLeftOffset();record=last.GetStart()
assert t.DeleteClips([last],False)
title=mp.AppendToTimeline([dict(mediaPoolItem=media,startFrame=source,endFrame=source+64,recordFrame=record,mediaType=1,trackIndex=2)])[0]
assert title.ImportFusionComp(setting);assert title.LoadFusionCompByName(title.GetFusionCompNameList()[-1]);title.SetClipColor('Orange')
m=mp.ImportMedia([str(logo)])[0];assert m
item=mp.AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=97,recordFrame=base+1314,mediaType=1,trackIndex=2)])[0]
c=item.AddFusionComp();assert c;c.Lock()
try:
 c.SetPrefs({'Comp.FrameFormat.Width':1080,'Comp.FrameFormat.Height':1920,'Comp.FrameFormat.Rate':50})
 bg=c.AddTool('Background');bg.SetAttrs({'TOOLS_Name':'Transparent_Over_Picture'})
 for k,v in dict(UseFrameFormatSettings=0,Width=1080,Height=1920,TopLeftAlpha=0,TopLeftRed=0,TopLeftGreen=0,TopLeftBlue=0).items():bg.SetInput(k,v)
 merge=c.AddTool('Merge');merge.SetAttrs({'TOOLS_Name':'EDIT_LOGO_POSITION_AND_POP'})
 merge.ConnectInput('Background',bg);merge.ConnectInput('Foreground',c.FindTool('MediaIn1'))
 merge.SetInput('Center',{1:.5,2:.23})
 q='min(max(time/14,0),1)'
 merge.Size.SetExpression(f'.65*(1-(1-{q})^3)+.035*sin(min(time,25)/4)*exp(-time/14)')
 merge.Blend.SetExpression('min(max(time/6,0),1)')
 c.FindTool('MediaOut1').ConnectInput('Input',merge)
finally:c.Unlock()
path=str(out/'Iris-Logo-Pop-Outro.comp');assert item.ExportFusionComp(path,1);assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1]);item.SetClipColor('Orange')
t.AddMarker(1314,'Yellow','IRIS LOGO POP','Official logo pops in on the final line; holds to picture end.',97)
t.SetCurrentTimecode('01:00:27:00');r.OpenPage('edit');assert r.GetProjectManager().SaveProject()
print('Logo clip',item.GetStart()-base,item.GetEnd()-base,'frames; closing title',title.GetDuration())

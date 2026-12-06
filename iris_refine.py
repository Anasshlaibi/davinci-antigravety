import math,wave,struct,random,json
exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 151' and t.GetName()=='Iris - Black Friday - Animated'
out=Path('iris-review').resolve();item=t.GetItemListInTrack('video',2)[0];c=item.GetFusionCompByIndex(item.GetFusionCompCount())
c.Lock()
try:
 # Give the principal duration a distinct two-column treatment.
 n=c.FindTool('ThirtyDaysTitle');n.SetInput('StyledText','30');n.SetInput('Size',.205);n.SetInput('Center',{1:.31,2:.82})
 n=c.FindTool('ThirtyDaysSub');n.SetInput('StyledText','JOURS\nCOMPLETS !');n.SetInput('Size',.06);n.SetInput('Center',{1:.61,2:.82})
 c.FindTool('ThirtyDaysPanelShape').SetInput('Height',.165)
 c.FindTool('ThirtyDaysAnimation').Size.SetExpression('.88+.12*(1-(1-min(max((time-352)/16,0),1))^3)')
 # Close shots need more room above the hairline.
 for name in ['Flash','Gifts']:
  c.FindTool(name+'Animation').Center.SetExpression('Point(.5,.555+.022*(1-(1-min(max((time-'+str(819 if name=='Flash' else 1046)+')/15,0),1))^3))')
 for name in ['Hook','Month','Calendar','Fridays','Flash','Gifts','FinalCTA']:
  c.FindTool(name+'PanelInk').SetInput('TopLeftAlpha',.76)
 c.FindTool('PricesPanelShape').SetInput('Height',.066)
 c.FindTool('PricesPanelShape').SetInput('Center',{1:.5,2:.18})
finally:c.Unlock()
path=str(out/'Iris-Black-Friday-Editable.comp');assert item.ExportFusionComp(path,item.GetFusionCompCount())
assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
# A few short, quiet transition accents support the four major reveals.
sr=48000;duration=(t.GetEndFrame()-t.GetStartFrame())/50;buf=[0.0]*round(duration*sr);rng=random.Random(14)
for st in [3.5,7.05,16.38,20.92]:
 for k in range(int(.22*sr)):
  tt=k/sr;en=math.sin(math.pi*min(tt/.22,1))**2*math.exp(-tt*16)
  v=.045*rng.uniform(-1,1)*en+.07*math.sin(2*math.pi*(110*tt-70*tt*tt))*math.exp(-tt*28)
  idx=round(st*sr)+k
  if idx<len(buf):buf[idx]+=v
sound=out/'Iris-reveal-accents.wav'
with wave.open(str(sound),'wb') as w:
 w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(b''.join(struct.pack('<h',int(max(-1,min(1,v))*32767)) for v in buf))
mp=p.GetMediaPool();m=mp.ImportMedia([str(sound)])[0];assert t.AddTrack('audio','stereo');tr=t.GetTrackCount('audio');t.SetTrackName('audio',tr,'IRIS / soft reveal accents')
assert mp.AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=t.GetEndFrame()-t.GetStartFrame()-1,recordFrame=t.GetStartFrame(),mediaType=2,trackIndex=tr)])
assert r.GetProjectManager().SaveProject();r.OpenPage('edit');print('Refined and saved')

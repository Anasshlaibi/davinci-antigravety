import os,sys,json
from pathlib import Path
os.environ['RESOLVE_SCRIPT_LIB']=r'C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll'
sys.path.insert(0,r'C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules')
import DaVinciResolveScript as d
r=d.scriptapp('Resolve'); assert r
p=r.GetProjectManager().GetCurrentProject();t=p.GetCurrentTimeline()
report={'project':p.GetName(),'timeline':t.GetName(),'start':t.GetStartFrame(),'end':t.GetEndFrame(),'settings':t.GetSetting(),'tracks':[]}
for typ in ['video','audio']:
 for tr in range(1,t.GetTrackCount(typ)+1):
  items=[]
  for i in t.GetItemListInTrack(typ,tr) or []:
   m=i.GetMediaPoolItem()
   items.append(dict(name=i.GetName(),start=i.GetStart(),end=i.GetEnd(),duration=i.GetDuration(),offset=i.GetLeftOffset(),path=m.GetClipProperty('File Path') if m else '',fusion=i.GetFusionCompCount()))
  report['tracks'].append(dict(type=typ,index=tr,items=items))
Path('smile-inspect.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!='settings'},indent=2))
print({k:v for k,v in report['settings'].items() if 'Resolution' in k or 'FrameRate' in k})

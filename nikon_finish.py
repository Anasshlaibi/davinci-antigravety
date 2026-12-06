exec(open('inspect_smile.py').read().split('report=')[0])
from PIL import Image,ImageDraw
import time, numpy as np
out=Path('nikon-commercial').resolve()
assert p.GetName()=='Untitled Project 148'
assert t.GetName()=='PAT_6149 - Creamy Daylight Grade'
it=t.GetItemListInTrack('video',1)[0]
assert it.GetName()=='PAT_6149.NEV'
assert t.GetSetting('colorScienceMode')=='davinciYRGBColorManagedv2'
assert t.GetSetting('colorSpaceOutput')=='Rec.709 Gamma 2.4'
assert it.GetNodeGraph().ApplyGradeFromDRX(str(out/'Commercial-Final.drx'),0)
print('Version',it.AddVersion('Commercial Reference v2',0))
assert t.SetName('PAT_6149 - Commercial Reference v2')
qa=Image.new('RGB',(1920,1080));report=[]
for idx,seconds in enumerate([10,35,75,120,145]):
 assert t.SetCurrentTimecode(f'01:{seconds//60:02d}:{seconds%60:02d}:12')
 time.sleep(.3)
 path=out/f'commercial-v2-{seconds}s.png'
 assert p.ExportCurrentFrameAsStill(str(path))
 im=Image.open(path)
 pix=np.asarray(im).astype(float)/255
 report.append({'seconds':seconds,'resolution':im.size,'black_pixels_percent':float(np.mean(np.max(pix,axis=2)<.005)*100),'clipped_white_pixels_percent':float(np.mean(np.min(pix,axis=2)>=.999)*100)})
 im.thumbnail((640,360));ImageDraw.Draw(im).text((12,12),f'{seconds}s',fill='white',stroke_width=2,stroke_fill='black');qa.paste(im,((idx%3)*640,(idx//3)*360))
qa=qa.crop((0,0,1920,720));qa.save(out/'commercial-v2-QA.jpg',quality=92)
im=Image.open(out/'commercial-v2-10s.png');im.thumbnail((1600,900));im.save(out/'Commercial-Reference-v2.jpg',quality=96)
assert t.SetCurrentTimecode('01:00:10:12')
assert r.GetProjectManager().SaveProject()
assert r.GetProjectManager().ExportProject(p.GetName(),str(out/'Commercial-Reference-v2.drp'))
(out/'commercial-v2-QA.json').write_text(json.dumps({'frames':report,'timelineSettings':t.GetSetting(),'version':it.GetCurrentVersion(),'nodes':[{'index':i,'label':it.GetNodeGraph().GetNodeLabel(i),'lut':it.GetNodeGraph().GetLUT(i)} for i in range(1,it.GetNodeGraph().GetNumNodes()+1)]},indent=2))
print(json.dumps(report,indent=2))

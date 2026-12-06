from pathlib import Path
import sys,json,subprocess
from PIL import Image
# Reuse the procedural illustrations; titles are rebuilt as native Fusion text.
src=Path('iris_power_assets.py').read_text(encoding='utf8').split("if '--stills' in sys.argv:")[0]
src=src.replace("im.alpha_composite(grad,(0,680))", "pass")
src=src.replace('a=t*4','a=t*1.5')
exec(src)
out=Path('iris-review/modular').resolve();out.mkdir(exist_ok=True)
text=lambda *a,**k:None
def show(base,layer,st,en,t,angle=0,scale=1):base.alpha_composite(layer)
specs=[
 dict(name='01 Clock Hook',st=0,en=3.25,box=[210,770,510,1050],scale=.76,cy=900),
 dict(name='02 Iris Website',st=3.5,en=5.5,box=[90,875,640,1090],scale=.78,cy=920),
 dict(name='03 Thirty Days',st=5.65,en=9.75,box=[150,748,560,1138],scale=.76,cy=912),
 dict(name='04 November Calendar',st=10.08,en=12.78,box=[150,748,560,1138],scale=.76,cy=912),
 dict(name='05 Friday Appointments',st=13.1,en=16.05,box=[70,950,670,1140],scale=.79,cy=948),
 dict(name='06 Flash Sale',st=16.4,en=18.38,box=[250,748,465,1060],scale=.66,cy=916),
 dict(name='07 Unbeatable Prices',st=18.5,en=20.6,box=[250,748,465,1060],scale=.60,cy=880),
 dict(name='08 Gift Reveal',st=20.95,en=24.55,box=[170,640,550,1130],scale=.72,cy=912),
 dict(name='09 Final Website',st=25.0,en=28.18,box=None,scale=1,cy=0),
]
for s in specs:
 n=round((s['en']-s['st'])*50);path=out/(s['name']+'.mov')
 cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','720x1280','-r','50','-i','pipe:0','-an','-vf','scale=1080:1920:flags=lanczos','-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le','-threads','4',str(path)]
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for j in range(n):
  t=s['st']+j/50
  layer=frame(t);im=clear()
  if s['box']:
   layer=layer.crop(s['box']);layer=layer.resize((round(layer.width*s['scale']),round(layer.height*s['scale'])),Image.Resampling.LANCZOS)
   im.alpha_composite(layer,((W-layer.width)//2,round(s['cy']-layer.height/2)))
  p.stdin.write(im.tobytes())
 p.stdin.close();assert p.wait()==0
 s['frames']=n;s['path']=str(path);print('Rendered',s['name'],flush=True)
(out/'clips.json').write_text(json.dumps(specs,indent=2),encoding='utf8')

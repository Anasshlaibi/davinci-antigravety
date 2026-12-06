from pathlib import Path
import json,subprocess,concurrent.futures,io,math
import cv2,numpy as np
from PIL import Image,ImageOps,ImageDraw,ImageFont,ImageFilter
out=Path('beach-vlog/cinematic').resolve();assets=out/'assets';assets.mkdir(exist_ok=True);plan=json.load(open(out/'plan.json'))
fonts=Path(r'C:\Windows\Fonts');arial=str(fonts/'arialbd.ttf');serif=str(fonts/'georgiai.ttf');script=str(fonts/'segoesc.ttf')
detector=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
def detect(s):
 b=subprocess.check_output(['ffmpeg','-v','error','-threads','1','-ss',str(s['source']+min(.7,s['duration']/2)),'-i',s['path'],'-frames:v','1','-vf','scale=960:-2','-f','image2pipe','-vcodec','mjpeg','-pix_fmt','yuvj420p','-threads','1','-'])
 im=cv2.imdecode(np.frombuffer(b,np.uint8),1);faces=detector.detectMultiScale(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),1.1,5,minSize=(55,55))
 return sorted(faces,key=lambda f:f[2]*f[3],reverse=True),im.shape[1],im.shape[0]
def center_text(d,text,y,font,fill):
 bb=d.textbbox((0,0),text,font=font);d.text(((1080-bb[2]+bb[0])/2,y),text,font=font,fill=fill)
def graphic(s):
 im=Image.new('RGBA',(1080,1920));d=ImageDraw.Draw(im);fx=s['fx']
 if fx=='title':
  center_text(d,'A DAY BY THE SEA',655,ImageFont.truetype(arial,34),'white')
  f=ImageFont.truetype(serif,162)
  while d.textbbox((0,0),'Casablanca',font=f)[2]>990:f=ImageFont.truetype(serif,f.size-2)
  center_text(d,'Casablanca',775,f,(255,242,172));center_text(d,'ANAS & HIBA',1005,ImageFont.truetype(arial,46),'white')
  d.line([(360,1100),(720,1091)],fill=(255,242,172),width=4)
 elif fx=='name':
  d.text((70,1440),s['label'],font=ImageFont.truetype(arial,76),fill='white');d.line([(70,1540),(290,1540)],fill=(255,242,172),width=5)
 elif s['label']:
  d.text((65,1490),s['label'],font=ImageFont.truetype(script,64),fill=(255,244,204),stroke_width=1)
 elif fx=='smile':
  for x,y,r in [(100,610,20),(940,890,25),(860,440,16)]:
   d.line([(x-r,y),(x+r,y)],fill=(255,245,201),width=4);d.line([(x,y-r),(x,y+r)],fill=(255,245,201),width=4)
 path=assets/f'graphic-{s["index"]}.png';im.save(path);return path
def photomotion(s):
 p=next(Path(r'C:\Users\HELIOS NEO 16\Videos\New folder').glob('*_0268_*.JPG'))
 photo=ImageOps.exif_transpose(Image.open(p)).convert('RGB');bg=ImageOps.fit(photo,(1080,1920)).filter(ImageFilter.GaussianBlur(35));bg=Image.blend(bg,Image.new('RGB',(1080,1920),(18,33,48)),.68)
 card=ImageOps.contain(photo,(1000,1050));card=ImageOps.expand(card,border=12,fill='white');bg.paste(card,((1080-card.width)//2,480))
 d=ImageDraw.Draw(bg)
 if s['kind']=='outro':
  center_text(d,'Casablanca',210,ImageFont.truetype(serif,150),(255,241,176));center_text(d,'ANAS & HIBA',1450,ImageFont.truetype(arial,52),'white');center_text(d,'a day worth keeping',1550,ImageFont.truetype(script,49),(255,241,176))
 else:center_text(d,'little moments',1430,ImageFont.truetype(script,70),(255,241,176))
 path=assets/f'photo-{s["index"]}.png';bg.save(path)
 filters=f"zoompan=z='1.02+0.025*on/{s['frames']}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=25"
 if s['kind']=='outro':filters+=f",fade=t=out:st={s['duration']-.55}:d=0.55"
 cmd=['ffmpeg','-v','error','-y','-loop','1','-i',str(path),'-vf',filters,'-an','-frames:v',str(s['frames']),'-c:v','h264_nvenc','-preset','p4','-cq','18','-pix_fmt','yuv420p',str(assets/s['asset'])]
 subprocess.run(cmd,check=True)
def encode(s):
 path=assets/s['asset']
 if path.exists():return
 if s['clip'].startswith('photo'):photomotion(s);print(s['index'],'photo ready',flush=True);return
 faces,tw,th=detect(s) if s['landscape'] else ([],0,0)
 cx=.5
 if s['clip'] in ['0284','0260']:cx=.62
 elif faces:
  x,y,w,h=faces[0];cx=(x+w/2)/tw
 elif s['landscape'] and s['clip'] not in ['0266','0262']:cx=.45
 s['crop_center']=cx
 graph=''
 if s['mode']=='duet':
  rects=[]
  pair=sorted(faces[:2],key=lambda f:f[0]) if len(faces)>=2 else []
  for k in range(2):
   if pair:
    x,y,w,h=pair[k];cy=(y+h*.5)/th;fx=(x+w*.5)/tw;rh=min(.96,max(.58,h/th*2.9))
   else:fx=[.32,.65][k];cy=.5;rh=.85
   # Crop each person around their face, instead of cutting the original frame in half.
   rw=min(1,rh*950/1080*0+rh*(1080/950)*(th/tw)) if tw else .55
   rw=max(.45,min(.70,rw));rh=min(1,rw*(tw/th)*(950/1080)) if th else .86
   rects.append((fx,cy,rw,rh))
  graph='[0:v]split=2[a][b];'
  for k,(fx,cy,rw,rh) in enumerate(rects):
   graph+=f"[{['a','b'][k]}]crop=w='trunc(iw*{rw}/2)*2':h='trunc(ih*{rh}/2)*2':x='max(0,min(iw-ow,iw*{fx}-ow/2))':y='max(0,min(ih-oh,ih*{cy+.09}-oh/2))',scale=1080:950,setsar=1[p{k}];"
  graph+='[p0][p1]vstack=inputs=2,pad=1080:1920:0:10:black[v0]'
 else:graph=f"[0:v]scale=-2:1920,crop=1080:1920:x='max(0,min(iw-1080,iw*{cx}-540))':y=0,setsar=1[v0]"
 night=int(s['clip'])>=285
 color='eq=contrast=1.035:saturation=0.98:gamma=1.015' if night else 'eq=contrast=1.025:saturation=1.025:gamma=1.01,colorbalance=rs=0.008:bs=-0.006'
 extra=[]
 if s['fx'] in ['push','smile']:extra.append(f"zoompan=z='1+0.035*on/{s['frames']}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=25")
 if s['fx']=='match':extra.append("zoompan=z='1+0.065*exp(-on/3)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=25")
 if s['fx']=='ramp':extra.append("setpts='if(lt(T,0.25),1.6*PTS,if(lt(T,2.5),(0.4+(T-0.25)*0.48)/TB,(1.48+T-2.5)/TB))'")
 filters=','.join([color]+extra+['fps=25','format=yuv420p']);graph+=f';[v0]{filters}[v1]';last='v1'
 cmd=['ffmpeg','-v','error','-y','-hwaccel','cuda','-threads','2','-ss',str(s['source']),'-i',s['path']]
 if s['label'] or s['fx']=='smile':
  pathgraphic=graphic(s);cmd+=['-loop','1','-i',str(pathgraphic)]
  duration=min(s['duration']-.1,2.6);graph+=f";[1:v]format=rgba,fade=t=in:st=0.12:d=0.3:alpha=1,fade=t=out:st={max(.3,duration-.3)}:d=0.3:alpha=1[g];[v1][g]overlay=0:0:shortest=1[v2]";last='v2'
 if s['fx']=='title':graph+=f';[{last}]eq=brightness=-0.05[v3]';last='v3'
 cmd+=['-filter_complex_threads','2','-filter_complex',graph,'-map',f'[{last}]','-an','-frames:v',str(s['frames']),'-r','25','-c:v','h264_nvenc','-preset','p4','-cq','18','-b:v','0','-pix_fmt','yuv420p',str(path)]
 result=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 if result.returncode:raise RuntimeError(result.stderr.decode(errors='replace')[-1800:])
 print(s['index'],s['clip'],s['fx'],'ready',flush=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(encode,plan['shots']))
(out/'plan.json').write_text(json.dumps(plan,indent=2))
print('Cinematic video selects ready',flush=True)

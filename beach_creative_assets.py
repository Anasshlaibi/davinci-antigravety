from pathlib import Path
import subprocess,json,concurrent.futures,io,math
import numpy as np,cv2
from PIL import Image,ImageOps,ImageDraw,ImageFont,ImageFilter
out=Path('beach-vlog/creative').resolve();assets=out/'assets';assets.mkdir(exist_ok=True);plan=json.load(open(out/'plan.json'))
inventory=json.load(open('beach-vlog/inventory.json'));sources={s['name'].split('_')[-2]:s for s in inventory}
fonts=Path(r'C:\Windows\Fonts');impact=str(fonts/'impact.ttf');arial=str(fonts/'arialbd.ttf');script=str(fonts/'segoesc.ttf')
face=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
def crop_center(s):
 if s['clip'] in ['0266']:return .5
 if s['clip'] in ['0269','0284']:return .62
 b=subprocess.check_output(['ffmpeg','-v','error','-threads','1','-ss',str(s['source']+min(.5,s['duration']/2)),'-i',s['path'],'-frames:v','1','-vf','scale=640:-2','-f','image2pipe','-vcodec','mjpeg','-pix_fmt','yuvj420p','-threads','1','-'])
 im=cv2.imdecode(np.frombuffer(b,np.uint8),1);faces=face.detectMultiScale(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),1.12,5,minSize=(45,45))
 if len(faces):
  x,y,w,h=max(faces,key=lambda r:r[2]*r[3]);return min(.82,max(.18,(x+w/2)/im.shape[1]))
 return .45
def encode(s):
 path=assets/s['asset']
 if path.exists():return
 if s['clip'].startswith('photo'):
  photo=next(Path(r'C:\Users\HELIOS NEO 16\Videos\New folder').glob('*_'+s['clip'][5:]+'_*.JPG'))
  im=ImageOps.exif_transpose(Image.open(photo)).convert('RGB');base=ImageOps.fit(im,(1080,1920)).filter(ImageFilter.GaussianBlur(30));base=Image.blend(base,Image.new('RGB',(1080,1920),(15,31,60)),.65)
  card=ImageOps.contain(im,(1000,1040));card=ImageOps.expand(card,border=12,fill='white');base.paste(card,((1080-card.width)//2,430))
  base.save(assets/(s['asset']+'.png'))
  draw_special(s,[base],path);print(s['index'],s['fx'],'ready',flush=True);return
 cx=crop_center(s) if s['landscape'] and s['mode']!='duo' else .5;s['crop_center']=cx
 normal=f"scale=-2:1920,crop=1080:1920:x='max(0,min(iw-1080,iw*{cx}-540))':y=0,setsar=1"
 cmd=['ffmpeg','-v','error','-y','-hwaccel','cuda','-threads','2','-ss',str(s['source']),'-i',s['path']]
 fx=s['fx'];graph=''
 if s['mode']=='duo':
  graph="[0:v]split=2[a][b];[a]crop=iw/2:ih:0:0,scale=1080:-2,crop=1080:950:0:(ih-950)*0.34,setsar=1[a1];[b]crop=iw/2:ih:iw/2:0,scale=1080:-2,crop=1080:950:0:(ih-950)*0.34,setsar=1[b1];[a1][b1]vstack=inputs=2,pad=1080:1920:0:10:black[v0]"
 elif fx=='triptych':
  night=int(s['clip'])>=285;top=sources['0288' if night else '0260'];bottom=sources['0289' if night else '0266']
  cmd+=['-ss','14' if night else '4','-i',top['path'],'-ss','27' if night else '27','-i',bottom['path']]
  graph="[1:v]scale=1080:640:force_original_aspect_ratio=increase,crop=1080:640,setsar=1[t];[0:v]scale=1080:640:force_original_aspect_ratio=increase,crop=1080:640,setsar=1[m];[2:v]scale=1080:640:force_original_aspect_ratio=increase,crop=1080:640,setsar=1[b];[t][m][b]vstack=inputs=3[v0]"
 elif fx=='split':
  alt=sources['0267'];cmd+=['-ss','12','-i',alt['path']]
  graph=f"[0:v]{normal},crop=1080:950:0:100[a];[1:v]scale=-2:1920,crop=1080:950:(iw-1080)*0.42:150,setsar=1[b];[a][b]vstack=inputs=2,pad=1080:1920:0:10:black[v0]"
 else:graph=f'[0:v]{normal}[v0]'
 filters=[]
 if fx in ['snap','whip','echo']:
  filters.append("zoompan=z='1+0.11*exp(-on/2.4)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=25")
 if fx=='whip':filters.append("rgbashift=rh=10:bh=-10:enable='lt(t,0.12)'")
 if fx=='echo':filters.append("tmix=frames=3:weights='1 0.3 0.15':enable='lt(t,0.16)'")
 if fx in ['snap','whip']:filters.append("eq=brightness='0.08*exp(-n/1.5)':eval=frame")
 if fx=='ramp':filters.append("setpts='if(lt(T,0.3),2*PTS,if(lt(T,2.7),(0.6+(T-0.3)*0.4)/TB,(1.56+T-2.7)/TB))'")
 filters+=['fps=25','format=yuv420p'];graph+=';[v0]'+','.join(filters)+'[v]'
 temp=assets/(s['asset']+'.base.mp4') if fx in ['cutout','title'] else path
 cmd+=['-filter_complex_threads','2','-filter_complex',graph,'-map','[v]','-an','-frames:v',str(s['frames']),'-r','25','-c:v','h264_nvenc','-preset','p4','-cq','19','-b:v','0','-pix_fmt','yuv420p',str(temp)]
 r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 if r.returncode:raise RuntimeError(f"Shot {s['index']}: {r.stderr.decode(errors='replace')[-1400:]}")
 if fx in ['cutout','title']:
  cap=cv2.VideoCapture(str(temp));frames=[]
  while True:
   ok,frame=cap.read()
   if not ok:break
   frames.append(Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)))
  cap.release();draw_special(s,frames,path)
 print(s['index'],s['clip'],s['fx'],'ready',flush=True)
def centered(d,text,y,font,fill,stroke=0):
 box=d.textbbox((0,0),text,font=font);d.text(((1080-box[2]+box[0])/2,y),text,font=font,fill=fill,stroke_width=stroke,stroke_fill=(18,25,35))
def draw_special(s,frames,path):
 fx=s['fx'];count=s['frames'];mask=None;frozen=frames[min(6,len(frames)-1)]
 if fx=='cutout':
  small=np.array(frozen.resize((540,960)));seed=np.zeros((960,540),np.uint8)
  if s['clip']=='0267':
   pts=np.array([(540,65),(440,60),(330,65),(260,115),(250,146),(222,184),(216,240),(203,260),(205,309),(199,339),(211,364),(226,376),(227,427),(239,469),(232,485),(244,506),(290,510),(244,559),(208,607),(176,660),(158,704),(150,746),(122,784),(68,784),(0,804),(0,960),(540,960)],np.int32)
   poly=np.zeros((960,540),np.uint8);cv2.fillPoly(poly,[pts],1)
   seed[:]=cv2.GC_PR_BGD;seed[poly==1]=cv2.GC_PR_FGD
   seed[cv2.erode(poly,np.ones((21,21),np.uint8))==1]=cv2.GC_FGD
   seed[cv2.dilate(poly,np.ones((29,29),np.uint8))==0]=cv2.GC_BGD
   cv2.grabCut(small,seed,None,np.zeros((1,65)),np.zeros((1,65)),5,cv2.GC_INIT_WITH_MASK)
  else:cv2.grabCut(small,seed,(35,10,470,945),np.zeros((1,65)),np.zeros((1,65)),5,cv2.GC_INIT_WITH_RECT)
  matte=np.where((seed==1)|(seed==3),255,0).astype('uint8')
  contours,_=cv2.findContours(matte,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);clean=np.zeros_like(matte)
  if contours:cv2.drawContours(clean,[max(contours,key=cv2.contourArea)],-1,255,-1)
  mask=Image.fromarray(clean).resize((1080,1920)).filter(ImageFilter.GaussianBlur(1.2))
  mask.save(assets/f'cutout-mask-{s["index"]}.png')
 proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-video_size','1080x1920','-framerate','25','-i','-','-an','-c:v','h264_nvenc','-preset','p4','-cq','19','-pix_fmt','yuv420p',str(path)],stdin=subprocess.PIPE)
 for j in range(count):
  im=frames[min(j,len(frames)-1)].copy()
  if fx=='cutout' and j<22:
   bg=ImageOps.grayscale(frozen).convert('RGB');im=Image.blend(bg,Image.new('RGB',(1080,1920),(18,39,74)),.65)
   outline=mask.filter(ImageFilter.MaxFilter(17));off=round(125*math.exp(-j/5))
   im.paste((223,246,68),(-off,0),outline);im.paste((248,245,224),(off,0),outline);im.paste(frozen,(0,0),mask)
   d=ImageDraw.Draw(im);label=s['label'] or 'CASA'
   f=ImageFont.truetype(impact,190 if len(label)<8 else 135)
   centered(d,label,1420-round(100*math.exp(-j/3)),f,(234,250,73),2)
   centered(d,'MINI VLOG / ANAS + HIBA',1690,ImageFont.truetype(arial,35),'white')
  elif fx=='title':
   im=Image.blend(im,Image.new('RGB',(1080,1920),(5,19,39)),.23);d=ImageDraw.Draw(im)
   phase=j/12.2
   centered(d,'CASA',500-round(180*math.exp(-j/3)),ImageFont.truetype(impact,275),(239,250,74),2)
   if phase>=1:centered(d,'BLANCA',790-round(120*math.exp(-(j-12)/3)),ImageFont.truetype(impact,220),'white',2)
   if phase>=2:centered(d,'ANAS + HIBA',1130,ImageFont.truetype(arial,70),(239,250,74))
   if phase>=3:centered(d,'A MINI VLOG BY THE SEA',1270,ImageFont.truetype(arial,37),'white')
   d.line([(160,1370),(920,1355)],fill=(239,250,74),width=7)
  elif fx in ['photo','end']:
   z=1+.055*math.exp(-j/4);w,h=round(1080/z),round(1920/z);im=im.crop(((1080-w)//2,(1920-h)//2,(1080+w)//2,(1920+h)//2)).resize((1080,1920),Image.Resampling.LANCZOS)
   d=ImageDraw.Draw(im)
   if fx=='end':
    centered(d,'CASA,',110,ImageFont.truetype(impact,230),(239,250,74),2);centered(d,'ON REPEAT.',1360,ImageFont.truetype(impact,145),'white',2);centered(d,'ANAS + HIBA',1610,ImageFont.truetype(arial,55),(239,250,74))
   else:centered(d,'MEMORY '+('01' if s['clip'].endswith('0268') else '02'),1430,ImageFont.truetype(impact,120),(239,250,74),2)
  if j in [2,10,20]:im.resize((270,480)).save(assets/f'check-{s["index"]}-{j}.jpg')
  proc.stdin.write(np.asarray(im).tobytes())
 proc.stdin.close();assert proc.wait()==0
with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(encode,plan['shots']))
(out/'plan.json').write_text(json.dumps(plan,indent=2))
print('Creative video assets ready',flush=True)

from pathlib import Path
import json,subprocess,concurrent.futures,io,cv2,numpy as np
from PIL import Image,ImageOps,ImageDraw,ImageFont,ImageFilter
out=Path('beach-vlog').resolve();assets=out/'assets';assets.mkdir(exist_ok=True);plan=json.load(open(out/'edit-plan.json'))
fontroot=Path(r'C:\Windows\Fonts');reg=str(fontroot/'arial.ttf');bold=str(fontroot/'arialbd.ttf');serif=str(fontroot/'georgiai.ttf');script=str(fontroot/'segoesc.ttf')
def centered(d,text,y,font,fill):
 box=d.textbbox((0,0),text,font=font);d.text(((1080-(box[2]-box[0]))/2,y),text,font=font,fill=fill,stroke_width=0)
def text_layer(title,subtitle,path,mainfont=serif,size=155):
 im=Image.new('RGBA',(1080,1920));d=ImageDraw.Draw(im)
 centered(d,'MINI VLOG / 01' if title=='Casablanca' else 'CASABLANCA',675,ImageFont.truetype(bold,32),(255,255,255,255))
 f=ImageFont.truetype(mainfont,size)
 while d.textbbox((0,0),title,font=f)[2]>990:size-=2;f=ImageFont.truetype(mainfont,size)
 centered(d,title,745,f,(249,243,112,255));centered(d,subtitle,950,ImageFont.truetype(bold,38),(255,255,255,255))
 d.line([(350,1030),(510,1042),(730,1024)],fill=(249,243,112,255),width=5)
 # Hand-drawn sun detail.
 d.ellipse((880,610,925,655),outline=(249,243,112,255),width=3)
 for a,b in [((902,592),(902,581)),((945,631),(958,631)),((935,600),(945,590))]:d.line([a,b],fill=(249,243,112,255),width=3)
 im.save(path)
text_layer('Casablanca','ANAS & HIBA / BY THE SEA',assets/'title.png')
for shot in plan['shots']:
 if shot['label'] and shot['kind']!='title':
  im=Image.new('RGBA',(1080,1920));d=ImageDraw.Draw(im)
  d.text((65,1490),shot['label'],font=ImageFont.truetype(script,70),fill=(255,249,210,255),stroke_width=1)
  im.save(assets/f'label-{shot["index"]:02d}.png')
root=Path(r'C:\Users\HELIOS NEO 16\Videos\New folder');photos=sorted(root.glob('*.JPG'))
def photo(num):return next(p for p in photos if f'_{num}_' in p.name)
def print_card(photo_path,size):
 im=ImageOps.fit(ImageOps.exif_transpose(Image.open(photo_path)).convert('RGB'),(size[0]-28,size[1]-75),method=Image.Resampling.LANCZOS)
 canvas=Image.new('RGB',size,'white');canvas.paste(im,(14,14));return canvas
collage=Image.new('RGB',(1080,1920),(244,239,228));d=ImageDraw.Draw(collage)
centered(d,'little moments',100,ImageFont.truetype(serif,90),(39,49,49))
card=print_card(photo('0268'),(970,710));collage.paste(card.rotate(-3,expand=True,fillcolor=(244,239,228)),(15,340))
card=print_card(photo('0251'),(440,640));collage.paste(card.rotate(5,expand=True,fillcolor=(244,239,228)),(40,1040))
card=print_card(photo('0245'),(440,640));collage.paste(card.rotate(-4,expand=True,fillcolor=(244,239,228)),(550,1050))
centered(d,'ANAS + HIBA / CASABLANCA',1775,ImageFont.truetype(bold,33),(39,49,49));collage.save(assets/'collage.jpg')
end=Image.new('RGB',(1080,1920),(244,239,228));d=ImageDraw.Draw(end)
centered(d,'a day well spent.',210,ImageFont.truetype(serif,95),(39,49,49))
end.paste(print_card(photo('0268'),(1000,900)),(40,540));centered(d,'ANAS & HIBA',1510,ImageFont.truetype(bold,52),(39,49,49));centered(d,'Casablanca memories',1600,ImageFont.truetype(script,53),(59,79,76));end.save(assets/'outro.jpg')
face=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
def get_cx(shot):
 if shot['clip'] in ['0266']:return .50
 if shot['clip'] in ['0284','0269']:return .64
 path=out/'review'/(Path(shot['path']).stem+'.jpg')
 # Read a frame from the exact selected passage rather than a generic source thumbnail.
 b=subprocess.check_output(['ffmpeg','-v','error','-threads','1','-ss',str(shot['source']+shot['duration']/2),'-i',shot['path'],'-map','0:v:0','-frames:v','1','-vf','scale=640:-2','-f','image2pipe','-vcodec','mjpeg','-threads','1','-'])
 im=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_COLOR);gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
 faces=face.detectMultiScale(gray,1.12,5,minSize=(40,40))
 if len(faces):
  if shot['mode']=='wide':
   large=sorted(faces,key=lambda a:a[2]*a[3],reverse=True)[:2]
   return min(.70,max(.30,float(np.mean([x+w/2 for x,y,w,h in large]))/im.shape[1]))
  x,y,w,h=max(faces,key=lambda a:a[2]*a[3]);return min(.82,max(.18,(x+w/2)/im.shape[1]))
 return .5
def build(shot):
 path=assets/shot['asset']
 if path.exists():return
 frames=shot['frames'];dur=frames/25
 if shot['kind'] in ['photos','outro']:
  still=assets/('collage.jpg' if shot['kind']=='photos' else 'outro.jpg')
  cmd=['ffmpeg','-v','error','-y','-loop','1','-i',str(still),'-vf',f"zoompan=z='1+0.018*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=25,format=yuv420p"]
 else:
  cmd=['ffmpeg','-v','error','-y','-hwaccel','cuda','-threads','2','-ss',str(shot['source']),'-i',shot['path']]
  mode=shot['mode'];wide=mode=='wide';inputs=1;graph=''
  if wide:
   graph="[0:v]split=2[b][f];[b]scale=1080:1920,drawbox=x=0:y=0:w=iw:h=ih:color=0xf4efe4:t=fill[b2];[f]scale=1020:-2,pad=1050:ih+30:15:15:white[f2];[b2][f2]overlay=(W-w)/2:(H-h)/2,setsar=1[v0]"
  else:
   cx=get_cx(shot) if shot['landscape'] else .5;shot['crop_center']=cx
   graph=f"[0:v]scale=-2:1920,crop=1080:1920:x='max(0,min(iw-1080,iw*{cx}-540))':y=0,setsar=1[v0]"
  current='v0'
  if shot['kind']=='title':
   cmd+=['-loop','1','-i',str(assets/'title.png')];graph+=";[1:v]format=rgba,fade=t=in:st=0:d=0.35:alpha=1,fade=t=out:st=2.95:d=0.45:alpha=1[ttl];[v0]eq=brightness=-0.12[vb];[vb][ttl]overlay=0:0:shortest=1[v1]";current='v1'
  elif shot['label']:
   cmd+=['-loop','1','-i',str(assets/f'label-{shot["index"]:02d}.png')];graph+=f";[1:v]format=rgba,fade=t=in:st=0.1:d=0.25:alpha=1,fade=t=out:st={min(dur-.4,2.3)}:d=0.35:alpha=1[lab];[v0][lab]overlay=0:0:shortest=1[v1]";current='v1'
  if shot['index']==0:graph+=f';[{current}]fade=t=in:st=0:d=0.12[v2]';current='v2'
  graph+=f';[{current}]fps=25,format=yuv420p[v]';cmd+=['-filter_complex',graph,'-map','[v]']
 cmd+=['-an','-frames:v',str(frames),'-r','25','-c:v','h264_nvenc','-preset','p4','-cq','19','-b:v','0','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
 subprocess.run(cmd,check=True,stderr=subprocess.PIPE)
 print(shot['index'],shot['clip'],shot['kind'],'ready',flush=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(build,plan['shots']))
(out/'edit-plan.json').write_text(json.dumps(plan,indent=2))
print('All video selects ready',flush=True)

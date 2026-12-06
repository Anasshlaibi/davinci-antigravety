from pathlib import Path
import json,subprocess,cv2,numpy as np,math
from PIL import Image,ImageDraw
out=Path('beach-vlog/cinematic').resolve();plan=json.load(open(out/'plan.json'));last=plan['shots'][-1];count=last['frames']
cap=cv2.VideoCapture('beach-vlog/nose-gag/Nose-and-Mouth-Little-Face.mp4');raw=[]
while True:
 ok,frame=cap.read()
 if not ok:break
 raw.append(Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)))
cap.release()
path=out/'Little-Face-Final-Wink.mov'
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-video_size','1080x1920','-framerate','25','-i','-','-an','-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le','-threads','4',str(path)],stdin=subprocess.PIPE)
for j in range(count):
 canvas=Image.new('RGBA',(1080,1920))
 if 20<=j<52:
  n=j-20;im=raw[min(n+6,len(raw)-1)].crop((120,490,960,1510)).resize((220,270),Image.Resampling.LANCZOS).convert('RGBA')
  mask=Image.new('L',(220,270));d=ImageDraw.Draw(mask);d.ellipse((4,4,216,266),fill=255);im.putalpha(mask)
  angle=5*math.sin(n*.4)*math.exp(-n/18);im=im.rotate(angle,Image.Resampling.BICUBIC,expand=True)
  x=round(780+360*math.exp(-n/2.1));y=1080-round(16*math.sin(n*.5)*math.exp(-n/20))
  canvas.alpha_composite(im,(x,y))
 p.stdin.write(np.asarray(canvas).tobytes())
p.stdin.close();assert p.wait()==0
print('A short final wink callback ready',flush=True)

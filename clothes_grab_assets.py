from pathlib import Path
import cv2,numpy as np,subprocess,json
out=Path('clothes-grab').resolve();W,H=540,960
src=out/'Before-Clothes-Accent.mp4'
events=[('Garment-Appear',503,18,'reveal'),('Hood-Pull-Soft',716,24,'hood'),('Fabric-Pull-Soft',811,26,'front')]
yy,xx=np.mgrid[:H,:W]
for name,start,count,kind in events:
 if kind=='reveal' and (out/(name+'.mov')).exists():continue
 cap=cv2.VideoCapture(str(src));cap.set(cv2.CAP_PROP_POS_FRAMES,start)
 path=out/(name+'.mov')
 proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size','1080x1920','-framerate','50','-i','-','-an','-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le','-threads','4',str(path)],stdin=subprocess.PIPE)
 for j in range(count):
  ok,im=cap.read();assert ok
  hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV);h,s,v=cv2.split(hsv)
  if kind=='reveal':
   roi=(xx>100)&(xx<470)&(yy>300)&(yy<925)
   selected=(h>77)&(h<115)&(s>82)&(v<145)&roi
  else:
   roi=np.ones((H,W),dtype=bool)
   selected=(h>65)&(h<110)&(s>85)&(v>30)&(v<245)&roi
  mask=(selected*255).astype('uint8')
  if kind=='reveal':
   seed=np.full((H,W),cv2.GC_PR_BGD,np.uint8)
   seed[~roi]=cv2.GC_BGD;seed[selected]=cv2.GC_PR_FGD
   sure=selected&(v<100)&(yy>440)&(yy<800)&(xx>150)&(xx<360)
   seed[sure]=cv2.GC_FGD
   cv2.grabCut(im,seed,None,np.zeros((1,65)),np.zeros((1,65)),3,cv2.GC_INIT_WITH_MASK)
   mask=np.where((seed==1)|(seed==3),255,0).astype('uint8')
  mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((11,11),np.uint8))
  contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
  clean=np.zeros_like(mask)
  for c in contours:
   if cv2.contourArea(c)>1500:cv2.drawContours(clean,[c],-1,255,-1)
  mask=cv2.GaussianBlur(clean.astype('float32')/255,(0,0),1.4)
  edge=cv2.dilate(mask,np.ones((5,5),np.uint8))-cv2.erode(mask,np.ones((3,3),np.uint8))
  if kind=='reveal':
   fill=max(0,1-j/7)*.88
   alpha=np.maximum(mask*fill,edge*max(0,1-j/count)*.8)
  else:
   cx,cy=(320,320) if kind=='hood' else (120,420)
   radius=25+j*24;distance=np.sqrt((xx-cx)**2+(yy-cy)**2)
   ring=np.exp(-((distance-radius)/25)**2)
   fade=np.sin(np.pi*(j+1)/(count+1))
   alpha=(mask*ring*.32+edge*ring*.95)*fade
   alpha*=np.exp(-(((xx-cx)/370)**2+((yy-cy)/400)**2))
  glow=cv2.GaussianBlur(alpha,(0,0),7)*.25
  alpha=np.clip(alpha+glow,0,1)
  rgba=np.empty((H,W,4),np.uint8);rgba[:,:,:3]=[237,255,250];rgba[:,:,3]=(alpha*255).astype('uint8')
  if j in [1,5,10]:
   comp=(im.astype(float)*(1-alpha[:,:,None])+np.array([250,255,237])*alpha[:,:,None]).astype('uint8')
   cv2.imwrite(str(out/f'{name}-check-{j}.jpg'),comp)
  rgba=cv2.resize(rgba,(1080,1920),interpolation=cv2.INTER_LINEAR)
  proc.stdin.write(rgba.tobytes())
 proc.stdin.close();assert proc.wait()==0;cap.release();print(name,'ready',flush=True)
(out/'effect-cues.json').write_text(json.dumps(events))

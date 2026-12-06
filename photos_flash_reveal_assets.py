from pathlib import Path
import subprocess,math
import numpy as np
from PIL import Image,ImageOps,ImageDraw,ImageFilter
import cv2
out=Path('photos-fashion/flash-reveal').resolve();out.mkdir(exist_ok=True)
W,H=1080,1920
jobs=[(4738,10),(4858,10),(4825,11),(4898,11),(4721,9),(4935,12),(4754,8),(4875,11),(4834,14),(4913,14)]
mask=Image.new('L',(W,H));d=ImageDraw.Draw(mask)
pts=[(52,360),(54,236),(45,226),(36,199),(25,196),(18,179),(18,145),(28,111),(56,91),(73,85),(77,67),(72,53),(74,33),(87,21),(105,18),(121,23),(128,35),(125,54),(118,67),(117,84),(141,92),(154,115),(163,145),(162,174),(156,197),(143,210),(139,237),(142,360)]
d.polygon([(round(x*W/200),round(y*H/360)) for x,y in pts],fill=255);mask=mask.filter(ImageFilter.GaussianBlur(2))
# Refine the outline against the actual photograph, including hair and sleeves.
ref=ImageOps.fit(ImageOps.exif_transpose(Image.open(r'D:\editing\reels\DSC_4738.JPG')).convert('RGB'),(540,960))
coarse=np.asarray(mask.resize((540,960)))>128
seed=np.where(coarse,cv2.GC_PR_FGD,cv2.GC_PR_BGD).astype('uint8')
inside=cv2.erode(coarse.astype('uint8'),np.ones((13,13),np.uint8))
outside=cv2.dilate(coarse.astype('uint8'),np.ones((45,45),np.uint8))
seed[280:570,215:325]=cv2.GC_FGD;seed[100:170,245:300]=cv2.GC_FGD;seed[outside==0]=cv2.GC_BGD
cv2.grabCut(np.asarray(ref),seed,None,np.zeros((1,65)),np.zeros((1,65)),5,cv2.GC_INIT_WITH_MASK)
mask=Image.fromarray(np.where((seed==1)|(seed==3),255,0).astype('uint8')).resize((W,H),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(.8))
mask.save(out/'subject-mask.png')
def zoom(im,z):
 w,h=int(W/z),int(H/z);return im.crop(((W-w)//2,(H-h)//2,(W+w)//2,(H+h)//2)).resize((W,H),Image.Resampling.LANCZOS)
path=out/'Fashion-Flash-Reveal-Montage.mp4'
proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate','25','-i','-','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-threads','4',str(path)],stdin=subprocess.PIPE)
for n,dur in jobs:
 im=ImageOps.fit(ImageOps.exif_transpose(Image.open(fr'D:\editing\reels\DSC_{n}.JPG')).convert('RGB'),(W,H),method=Image.Resampling.LANCZOS)
 for f in range(dur):
  frame=im.copy()
  if n==4738:
   alpha=[1,.88,.28,0][min(f,3)]
   if alpha:frame=Image.composite(Image.new('RGB',(W,H),'white'),frame,mask.point(lambda v:int(v*alpha)))
   frame=zoom(frame,1+.055*math.exp(-f/2))
  elif n in [4825,4754]:frame=zoom(frame,1+.14*math.exp(-f/1.5))
  elif n==4721 and f<3:
   ghost=Image.new('RGB',(W,H));ghost.paste(im,(int(65*(1-f/3)),0));frame=Image.blend(frame,ghost,.25*(1-f/3))
  elif n==4834 and f<3:
   # Fast alternating horizontal panels resolve into the complete photograph.
   frame=Image.new('RGB',(W,H),(246,244,240))
   for k in range(6):
    y0=k*H//6;y1=(k+1)*H//6;strip=im.crop((0,y0,W,y1));shift=round((1-f/3)*W*.32)*(1 if k%2 else -1);frame.paste(strip,(shift,y0))
  else:frame=zoom(frame,1+.018*f/max(dur-1,1))
  proc.stdin.write(np.asarray(frame).tobytes())
 proc.stdin.flush()
 print(n,'ready',flush=True)
proc.stdin.close();assert proc.wait()==0
print(path,flush=True)

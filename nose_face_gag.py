from pathlib import Path
import subprocess,cv2,numpy as np,math,wave,json
from PIL import Image,ImageDraw,ImageFont,ImageFilter
out=Path('beach-vlog/nose-gag').resolve();W,H=1080,1920;count=42
src=Path(r'C:\Users\HELIOS NEO 16\Videos\New folder\DJI_20261022182635_0244_D.MP4')
raw=subprocess.check_output(['ffmpeg','-v','error','-hwaccel','cuda','-ss','2.96','-i',str(src),'-t','1.68','-vf','scale=1080:1920,fps=25','-an','-f','rawvideo','-pix_fmt','rgb24','-'])
frames=np.frombuffer(raw,np.uint8).reshape(-1,H,W,3);assert len(frames)>=count
# Follow the real nostrils so that the puppet retains the moving mouth.
pts=np.array([[[494.,874.]],[[582.,882.]]],np.float32);prev=cv2.cvtColor(frames[0],cv2.COLOR_RGB2GRAY)
tracked=[]
for j,frame in enumerate(frames[:count]):
 gray=cv2.cvtColor(frame,cv2.COLOR_RGB2GRAY)
 if j:
  new,status,_=cv2.calcOpticalFlowPyrLK(prev,gray,pts,None,winSize=(35,35),maxLevel=4)
  if status is not None and status.all():pts=new
 tracked.append(pts[:,0,:].copy());prev=gray
video=out/'Nose-and-Mouth-Little-Face.mp4'
proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-video_size','1080x1920','-framerate','25','-i','-','-an','-c:v','h264_nvenc','-preset','p4','-cq','17','-pix_fmt','yuv420p',str(video)],stdin=subprocess.PIPE)
font=ImageFont.truetype(r'C:\Windows\Fonts\comicbd.ttf',105)
for j,arr in enumerate(frames[:count]):
 original=Image.fromarray(arr);pair=tracked[j];center=pair.mean(axis=0);distance=float(np.linalg.norm(pair[1]-pair[0]));scale=distance/88.
 # Pin both nostrils to the same puppet coordinates; rotate with the real nose.
 target=np.array([[468.,677.],[611.,677.]],np.float32)
 v=pair[1]-pair[0];third=center+np.array([-v[1],v[0]])*4
 target3=(target[0]+target[1])/2+np.array([0.,572.])
 matrix=cv2.getAffineTransform(np.vstack([pair,third]).astype('float32'),np.vstack([target,target3]).astype('float32'))
 stabilized=cv2.warpAffine(arr,matrix,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101)
 skin=Image.fromarray(stabilized)
 bg=Image.new('RGB',(W,H),(28,49,80));d=ImageDraw.Draw(bg)
 # Sparse pen marks keep the joke focused on the nostril eyes and actual lips.
 d.arc((65,300,205,435),200,330,fill=(249,241,180),width=6)
 d.arc((900,1430,1025,1545),15,145,fill=(249,241,180),width=5)
 headmask=Image.new('L',(W,H));md=ImageDraw.Draw(headmask);md.ellipse((135,510,945,1500),fill=255)
 outline=headmask.filter(ImageFilter.MaxFilter(13));bg.paste((250,245,221),(0,0),outline);bg.paste(skin,(0,0),headmask)
 gag=bg;gd=ImageDraw.Draw(gag)
 phase=max(0,j-6);grow=min(1,phase/4)
 for k,(cx,cy) in enumerate(target):
  cx,cy=float(cx),float(cy)
  blink=23<=j<=25
  if grow>0:
   rx=52*grow;ry=(7 if blink else 67)*grow
   gd.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill=(255,254,244),outline=(25,23,25),width=7)
   if not blink:
    # The real dark nostril opening becomes the pupil, rather than an extra eye elsewhere.
    gray=cv2.cvtColor(stabilized,cv2.COLOR_RGB2GRAY);dark=(gray<89).astype('uint8')*255
    area=np.zeros((H,W),np.uint8);cv2.ellipse(area,(round(cx),round(cy)),(38,31),0,0,360,255,-1)
    pupil=np.minimum(dark,area);pupil=cv2.morphologyEx(pupil,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    shift=round(8*math.sin((j-9)*.25))
    gag.paste(skin,(shift,0),Image.fromarray(pupil))
    gd=ImageDraw.Draw(gag);gd.ellipse((cx-9+shift,cy-14,cx+1+shift,cy-4),fill='white')
   brow_y=cy-103-(8*math.sin(j*.3+k))
   gd.arc((cx-54,brow_y-24,cx+55,brow_y+15),190,345,fill=(25,23,25),width=9)
 if 13<=j<=30:
  gd.text((740,330),'?',font=font,fill=(250,241,170),stroke_width=2)
 # A tiny squash and wobble sells the living doodle without warping her original shot.
 if 16<j<34:
  angle=1.4*math.sin((j-16)*.8);gag=gag.rotate(angle,resample=Image.Resampling.BICUBIC,fillcolor=(28,49,80))
 if j<6:
  q=(j/6)**2;cw=round(W*(1-q)+600*q);ch=round(cw*H/W)
  x=int(np.clip(center[0]-cw/2,0,W-cw));y=int(np.clip(center[1]+110-ch/2,0,H-ch))
  result=original.crop((x,y,x+cw,y+ch)).resize((W,H),Image.Resampling.LANCZOS)
 elif j>=38:result=Image.blend(gag,original,(j-37)/4)
 else:result=gag
 if j in [5,10,18,24,31,40]:result.resize((540,960)).save(out/f'preview-{j}.png')
 proc.stdin.write(np.asarray(result).tobytes())
proc.stdin.close();assert proc.wait()==0
# Original dialogue remains on its own track. These are small comic accents only.
sr=48000;sfx=np.zeros((round(count/25*sr),2),np.float32)
def tone(at,dur,f0,f1,amp):
 n=round(dur*sr);tt=np.arange(n)/sr;freq=f1+(f0-f1)*np.exp(-tt*15)
 ph=2*np.pi*np.cumsum(freq)/sr;sig=(np.sin(ph)+.2*np.sin(2*ph))*np.exp(-tt*12)*amp
 sig[:240]*=np.linspace(0,1,240);sig[-480:]*=np.linspace(1,0,480)
 a=round(at*sr);sfx[a:a+n,0]+=sig;sfx[a:a+n,1]+=sig
tone(.24,.32,780,180,.18);tone(.94,.09,900,340,.09);tone(1.48,.17,240,650,.10)
with wave.open(str(out/'Little-Face-Boing-and-Blink.wav'),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(sfx,-1,1)*32767).astype('<i2').tobytes())
(out/'tracking.json').write_text(json.dumps(dict(source=str(src),start=2.96,frames=count,nostrils=[p.tolist() for p in tracked]),indent=2))
print('42-frame nostril puppet and comic accents ready',flush=True)

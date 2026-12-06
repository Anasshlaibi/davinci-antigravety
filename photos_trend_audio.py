import subprocess,numpy as np,wave,json
from pathlib import Path
out=Path('photos-fashion/trend').resolve();sr=48000;frames=448;N=frames*1920
def decode(path,seconds=None,offset=0):
 cmd=['ffmpeg','-v','error','-ss',str(offset),'-i',str(path)]
 if seconds is not None:cmd+=['-t',str(seconds)]
 return np.frombuffer(subprocess.run(cmd+['-ac','2','-ar',str(sr),'-f','f32le','-'],stdout=subprocess.PIPE,check=True).stdout,np.float32).reshape(-1,2).copy()
reference=decode(r'C:\Users\HELIOS NEO 16\Downloads\To the left to the right.mp4',12.52)
reference*=.55/max(float(np.max(abs(reference))),.001)
music=np.zeros((N,2),np.float64);fx=np.zeros_like(music)
def put(dest,x,time,gain=1):
 start=round(time*sr);end=min(N,start+len(x))
 if end>start:dest[start:end]+=x[:end-start]*gain
put(music,reference,3)
# Soft echoes let the supplied trend audio resolve into the logo hold.
tail=reference[-int(.6*sr):].copy();tail*=np.linspace(1,0,len(tail))[:,None]
put(music,tail,15.52,.24);put(music,tail,16.12,.10)
ambience=decode(r'D:\editing\reels\PAT_4872.MOV',3,5.55)
ambience*=.06/max(float(np.max(abs(ambience))),.001);put(fx,ambience,0)
events=[('02-Curtain-close.wav',2.6,.75),('04-Main-shutter.wav',3,.95),('11-Detail-swish.wav',3.76,.45),('11-Detail-swish.wav',5.08,.42),('09-Hero-hit.wav',7.32,.55),('25-Tee-shutter.wav',7.32,.7),('23-Film-run.wav',8.04,.40),('13-Print-1-lands.wav',9.64,.75),('14-Print-2-lands.wav',9.8,.75),('15-Print-3-lands.wav',9.96,.75),('16-Print-4-lands.wav',10.12,.75),('11-Detail-swish.wav',12.04,.50),('25-Tee-shutter.wav',12.68,.65),('23-Film-run.wav',13.32,.40),('26-Final-print.wav',15.42,.75),('27-Logo-weight.wav',15.52,.75)]
for file,time,gain in events:put(fx,decode(Path('photos-fashion/v2')/file),time,gain)
fx[-int(.4*sr):]*=np.linspace(1,0,int(.4*sr))[:,None]
peak=float(np.max(abs(music+fx)));scale=min(1,.9/peak)
for name,array in [('Trend-Reference-Music.wav',music),('Trend-Camera-Paper-Accents.wav',fx),('Trend-Mix-Preview.wav',music+fx)]:
 with wave.open(str(out/name),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(array*scale,-.99,.99)*32767).astype('<i2').tobytes())
(out/'audio-edit.json').write_text(json.dumps({'reference_audio_start':3,'reference_used_seconds':12.52,'frames':448,'effects':events,'peak':peak*scale},indent=2))
print('Trend sound edit ready',flush=True)

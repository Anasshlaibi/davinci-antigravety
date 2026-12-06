import subprocess,json
import numpy as np
from pathlib import Path
from scipy.io import wavfile
out=Path('iris-review/power').resolve();sr=48000
root=Path('F:/SOOND');ess=root/'EssentialSFX_-_LandonBTW'
paths={'clock':root/'الساعة.mp3','paper':root/'Paper Sound Effects.mp3','click':root/'RYANS SFX MASTER/RH-MOUSECLICK.wav','whoosh':ess/'Whooshes/WHOOSH 12.wav','hit':ess/'Hits/HIT 7.wav','digital':ess/'Digital_Analog/DIGITAL ANALOG 11.wav','pop':root/'sfx 2025/SOUND DESIGN COLLECTION/ORGANIC/Stress/Stress_Pop_01.wav'}
cache={};mix=np.zeros((round(28.22*sr),2),dtype=np.float32)
events=[(.08,'hit',.065,.5),(.85,'clock',.045,1.25),(2.3,'pop',.075,.35),(3.45,'whoosh',.075,.45),(4.0,'click',.06,.18),(5.58,'paper',.075,.5),(7.08,'hit',.08,.55),(10.02,'paper',.07,.45),(13.1,'paper',.055,.35),(13.24,'click',.055,.15),(13.42,'click',.055,.15),(13.60,'click',.055,.15),(13.78,'click',.055,.15),(16.32,'whoosh',.08,.48),(16.6,'hit',.07,.5),(18.45,'digital',.055,.3),(20.86,'whoosh',.07,.5),(21.72,'pop',.08,.45),(24.95,'whoosh',.065,.45)]
for st,name,peak,dur in events:
 path=paths[name];assert path.exists(),path
 if name not in cache:
  raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-vn','-ar',str(sr),'-ac','2','-f','f32le','pipe:1'])
  a=np.frombuffer(raw,np.float32).reshape(-1,2).copy();cache[name]=a
 a=cache[name];env=np.max(np.abs(a),axis=1);idx=np.flatnonzero(env>max(env.max()*.14,.0001));start=max(0,int(idx[0])-round(.025*sr)) if len(idx) else 0
 a=a[start:start+round(dur*sr)].copy();a*=peak/max(np.max(np.abs(a)),1e-6)
 fade=min(round(.07*sr),len(a)//4);a[-fade:]*=np.linspace(1,0,fade)[:,None];a[:min(100,len(a))]*=np.linspace(0,1,min(100,len(a)))[:,None]
 j=round(st*sr);n=min(len(a),len(mix)-j);mix[j:j+n]+=a[:n]
wavfile.write(out/'Iris-Sound-Design.wav',sr,(np.clip(mix,-1,1)*32767).astype(np.int16))
(out/'sound-cues.json').write_text(json.dumps([dict(time=s,name=n,path=str(paths[n]),peak=p,duration=d) for s,n,p,d in events],ensure_ascii=False,indent=2),encoding='utf8')
print('Mixed',len(events),'cues from',len(paths),'library effects. Peak',float(np.abs(mix).max()))

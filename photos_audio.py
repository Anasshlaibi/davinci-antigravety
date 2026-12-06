import numpy as np,subprocess,json,wave
from pathlib import Path
out=Path('photos-fashion').resolve();sr=48000;duration=24;count=sr*duration;rng=np.random.default_rng(42)
beat=np.zeros(count,np.float64);fx=np.zeros(count,np.float64)
def put(dest,x,time,gain=1):
 start=round(time*sr);end=min(len(dest),start+len(x))
 if start<0:x=x[-start:];start=0
 if end>start:dest[start:end]+=x[:end-start]*gain
def kick():
 t=np.arange(int(.42*sr))/sr
 return np.sin(2*np.pi*(47*t+55*.020*(1-np.exp(-t/.020))))*np.exp(-t*12)*.7
def snare():
 t=np.arange(int(.22*sr))/sr;n=rng.normal(0,1,len(t));n=np.r_[0,np.diff(n)]
 return (.20*n+.15*np.sin(2*np.pi*185*t))*np.exp(-t*27)
def hat(open=False):
 t=np.arange(int((.17 if open else .055)*sr))/sr;n=rng.normal(0,1,len(t));n=np.r_[0,np.diff(n)]
 return n*np.exp(-t*(30 if open else 100))*.045
# 100 BPM original dark instrumental: dry drums, sub bass, sparse minor-key plucks.
for bar in range(10):
 start=bar*2.4
 for step in [0,1.5,2.75,3.5]:put(beat,kick(),start+step*.6,.6 if bar==0 else 1)
 for step in [1,3]:put(beat,snare(),start+step*.6,.65)
 for step in range(8):put(beat,hat(step==7),start+step*.3+(0.018 if step%2 else 0),.75)
 if bar>1:
  for offset in [.0,.9,1.8]:
   t=np.arange(int(.48*sr))/sr;freq=[55,49,43.6535,49][(bar-2)%4]
   tone=np.tanh(1.4*np.sin(2*np.pi*freq*t))*np.exp(-t*5)*.16
   put(beat,tone,start+offset)
  for step in [0,2.5]:
   t=np.arange(int(.8*sr))/sr;freq=[220,261.6256,329.6276,293.665][bar%4]
   pluck=(np.sin(2*np.pi*freq*t)+.2*np.sin(2*np.pi*freq*2*t))*np.exp(-t*7)*.055
   put(beat,pluck,start+step*.6)
entry=np.linspace(.30,.65,int(3.6*sr));beat[:len(entry)]*=entry
beat[int(23.1*sr):]*=np.linspace(1,0,count-int(23.1*sr))
def load(path):
 raw=subprocess.run(['ffmpeg','-v','error','-i',str(path),'-f','f32le','-ac','1','-ar',str(sr),'-'],stdout=subprocess.PIPE,check=True).stdout
 x=np.frombuffer(raw,np.float32).astype(float)
 if len(x) and max(abs(x))>0:
  idx=np.flatnonzero(abs(x)>max(abs(x))*.025)
  if len(idx):x=x[max(0,idx[0]-240):]
  x/=max(abs(x))
 return x
paths=[Path(r'E:\SOOND\RYANS SFX MASTER\RH-CAMERA1.wav'),Path(r'E:\SOOND\RYANS SFX MASTER\RH-CAMERA2.wav'),Path(r'E:\SOOND\RYANS SFX MASTER\RH-CAMERA3.wav')]
shutters=[load(path) for path in paths]
for j,time in enumerate([3.6,6,8.4,11.4,13.8,16.2,18.6,21]):put(fx,shutters[j%3][:sr],time,.24)
rapid=load(Path(r'E:\SOOND\drive-download-20260916T132503Z-1-001\camera shutter rapid.wav'))
for time in [4.2,6.1,14,16.4]:put(fx,rapid[:int(1.0*sr)],time,.095)
paper=load(Path(r'E:\SOOND\Paper Sound Effects.mp3'))
for time in [11.35,20.95]:put(fx,paper[:int(.65*sr)],time,.10)
transition=load(Path(r'E:\SOOND\EZCO - Odyssey SFX\TRANSITIONS\SweepHigh.wav'))
for time in [3.1,11.0,15.85,20.65]:put(fx,transition[:int(.8*sr)],time,.085)
fx[-int(.35*sr):]*=np.linspace(1,0,int(.35*sr))
def save(name,x):
 # Leave headroom for the separate stems when Resolve sums them.
 stereo=np.column_stack([x,x]);pcm=(np.clip(stereo,-.98,.98)*32767).astype('<i2')
 with wave.open(str(out/name),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes(pcm.tobytes())
save('Town-Team-Original-Beat.wav',beat*.8);save('Town-Team-Shutters-And-Transitions.wav',fx*.8)
save('Town-Team-Mix-Preview.wav',(beat+fx)*.8)
(out/'audio-sources.json').write_text(json.dumps({'bpm':100,'original_instrumental':True,'sfx':[str(x) for x in paths]+[str(Path(r'E:\SOOND\Paper Sound Effects.mp3')),str(Path(r'E:\SOOND\drive-download-20260916T132503Z-1-001\camera shutter rapid.wav')),str(Path(r'E:\SOOND\EZCO - Odyssey SFX\TRANSITIONS\SweepHigh.wav'))]},indent=2))
print('Audio ready; mix peak',float(max(abs((beat+fx)*.8))))

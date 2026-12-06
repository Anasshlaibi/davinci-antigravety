import numpy as np,subprocess,wave,json,math
from pathlib import Path
out=Path('photos-fashion/v2').resolve();out.mkdir(exist_ok=True);sr=48000;N=24*sr
root=Path('E:/SOOND');events=[]
def load(path,maxsec):
 raw=subprocess.run(['ffmpeg','-v','error','-i',str(path),'-t',str(maxsec+1),'-f','f32le','-ac','2','-ar',str(sr),'-'],stdout=subprocess.PIPE,check=True).stdout
 x=np.frombuffer(raw,np.float32).reshape(-1,2).copy()
 peak=np.max(abs(x));active=np.flatnonzero(np.max(abs(x),axis=1)>peak*.018)
 if len(active):x=x[max(0,int(active[0]) - 96):]
 x=x[:int(maxsec*sr)]
 if len(x):x=x/max(float(np.max(abs(x))),.001)
 fade=min(int(.025*sr),len(x)//3)
 if fade:x[:min(96,len(x))]*=np.linspace(0,1,min(96,len(x)))[:,None];x[-fade:]*=np.linspace(1,0,fade)[:,None]
 return x
def event(category,name,path,at,length,gain,pan=0,reverse=False):
 x=load(root/path,length)
 if reverse:x=x[::-1].copy()
 x*=gain
 if pan<0:x[:,1]*=1+pan*.65
 if pan>0:x[:,0]*=1-pan*.65
 frames=max(1,math.ceil(len(x)/sr*25));x=np.pad(x,((0,frames*1920-len(x)),(0,0)))
 events.append(dict(category=category,name=name,source=str(root/path),at=round(at*25),frames=frames,samples=x))
event('Cloth','Curtain brush',Path('MLSHV — SFX PACK 2.0/clothes whoosh.wav'),1.05,.55,.17,-.2)
event('Cloth','Curtain close',Path('MLSHV — SFX PACK 2.0/clothes whoosh.wav'),2.85,.55,.22,.1,True)
event('Camera','Camera charge',Path('bdaya camera sond pro.mp3'),3.10,.5,.22)
event('Camera','Main shutter',Path('RYANS SFX MASTER/RH-CAMERA4.wav'),3.60,.65,.40)
event('Camera','Booth mechanism',Path('drive-download-20260916T132503Z-1-001/camera shutter rapid.wav'),4.1,.75,.15)
event('Transition','Walk launch',Path('EZCO - Odyssey SFX/TRANSITIONS/Stutter003.wav'),5.82,.5,.20)
event('Cloth','Coat movement',Path('MLSHV — SFX PACK 2.0/clothes whoosh.wav'),6.0,.6,.24,.2)
event('Impact','Walk weight',Path('EZCO - Odyssey SFX/TRANSITIONS/808001.wav'),6.0,.8,.25)
event('Impact','Hero hit',Path('EZCO - Odyssey SFX/TRANSITIONS/LowBoom.wav'),8.4,1.0,.28)
event('Camera','Portrait snap',Path('RYANS SFX MASTER/RH-CAMERA2.wav'),8.4,.5,.28,-.1)
event('Cloth','Detail swish',Path('MLSHV — SFX PACK 2.0/clothes whoosh.wav'),9.60,.45,.20,-.3)
event('Transition','Vinyl stop into paper',Path('MLSHV — SFX PACK 2.0/vinyl.wav'),11.12,.35,.22)
for j,(pan,paper) in enumerate([(-.6,'RH-PAPER.wav'),(.6,'RH-PAPER2.wav'),(-.4,'RH-PAPER3.wav'),(.4,'RH-PAPER.wav')]):
 event('Paper',f'Print {j+1} lands',Path('RYANS SFX MASTER')/paper,11.4+j*.16,.38,.31,pan)
event('Impact','Print lock',Path('AcidBite - Elements SFX/Impacts/Epic Kick 1.wav'),12.08,.55,.16)
event('Transition','Car stutter',Path('EZCO - Odyssey SFX/TRANSITIONS/Stutter005.wav'),13.60,.45,.20)
event('Camera','Car camera pass',Path('RYANS SFX MASTER/RH-CAMERA3.wav'),13.8,.6,.34,.25)
event('Cloth','Jacket lift',Path('MLSHV — SFX PACK 2.0/clothes whoosh.wav'),15.25,.5,.20,-.15)
event('Transition','Reverse into garden',Path('EZCO - Odyssey SFX/TRANSITIONS/SweepHigh.wav'),15.82,.4,.18,0,True)
event('Impact','Garden drop',Path('EZCO - Odyssey SFX/TRANSITIONS/808002.wav'),16.2,.8,.26)
event('Camera','Film run',Path('drive-download-20260916T132503Z-1-001/camera shutter rapid.wav'),16.2,.7,.15)
event('Transition','Tee vinyl cut',Path('MLSHV — SFX PACK 2.0/vinyl.wav'),18.44,.35,.20)
event('Camera','Tee shutter',Path('RYANS SFX MASTER/RH-CAMERA1.wav'),18.6,.6,.33,-.2)
event('Paper','Final print',Path('RYANS SFX MASTER/RH-PAPER3.wav'),20.8,.45,.25)
event('Impact','Logo weight',Path('EZCO - Odyssey SFX/TRANSITIONS/LowBoom.wav'),21.0,1.3,.28)
event('Camera','Final camera release',Path('RYANS SFX MASTER/RH-CAMERA4.wav'),21.35,.65,.22)
music_path=Path('photos-fashion/Town-Team-Original-Beat.wav')
with wave.open(str(music_path),'rb') as w:music=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(float)/32768
music*=.86
for at in [3.6,8.4,11.4,13.8,16.2,18.6,21]:
 start=round((at-.04)*sr);end=min(N,start+int(.34*sr));l=end-start
 music[start:end]*=(.62+.38*np.linspace(0,1,l))[:,None]
mix=music.copy()
for e in events:
 start=e['at']*1920;end=min(N,start+len(e['samples']));mix[start:end]+=e['samples'][:end-start]
scale=min(1,.90/float(np.max(abs(mix))))
def save(name,x):
 with wave.open(str(out/name),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(x*scale,-.99,.99)*32767).astype('<i2').tobytes())
save('Beat-With-Sound-Design-Ducks.wav',music)
manifest=[]
for j,e in enumerate(events):
 name=f'{j+1:02d}-{e["name"].replace(" ","-")}.wav';save(name,e['samples'])
 manifest.append({k:v for k,v in e.items() if k!='samples'}|{'file':name})
save('V2-Sound-Mix-Preview.wav',mix)
(out/'sound-events.json').write_text(json.dumps(manifest,indent=2))
print('Sound events',len(events),'unique sources',len(set(e['source'] for e in events)),'peak',float(np.max(abs(mix)))*scale,flush=True)

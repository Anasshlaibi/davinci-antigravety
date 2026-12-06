from pathlib import Path
import json,subprocess,numpy as np,wave
out=Path('beach-vlog/cinematic').resolve();plan=json.load(open(out/'plan.json'));sr=48000;length=plan['frames']*1920
natural=np.zeros((length,2),np.float32);fx=natural.copy()
source=Path('beach_audio.py').read_text();exec(source[source.index('def decode'):source.index("for s in plan['shots']:")])
opening=decode(out/'Your-Edited-Opening.mp4',0,179/25);assert opening is not None;place(natural,opening,0)
for s in plan['shots']:
 if 'path' not in s:continue
 dialogue=s['kind']=='dialogue'
 af='highpass=f=115,lowpass=f=8500,afftdn=nf=-25:nr=6'
 if dialogue:af+=',loudnorm=I=-18:TP=-2:LRA=9'
 x=decode(s['path'],s['source'],s['duration'],af)
 if x is None:continue
 x=fades(x,.055)
 if not dialogue:
  peak=np.max(np.abs(x));x*=min(1,.20/max(peak,.01))
 place(natural,x,s['start']/25,1 if dialogue else .20)
song=next(Path(r'C:\Users\HELIOS NEO 16\Downloads').glob("Find 'i know every think aboutnu'*.mp3"))
raw=decode(song,0,None,'loudnorm=I=-17:TP=-2:LRA=9');assert raw is not None
loop=fades(raw[:round(58.5142857*sr)].copy(),.008)
music=np.zeros_like(natural);a=179*1920;repeated=np.tile(loop,(3,1));music[a:]=repeated[:length-a]
env=np.ones(length,np.float32)*.80
for s in plan['shots']:
 b=s['start']*1920;c=b+s['frames']*1920
 if s['kind']=='dialogue':env[b:c]=.22
 elif s['kind']=='ambient':env[b:c]=.45
small=env[::480];small=np.convolve(np.pad(small,(25,25),mode='edge'),np.ones(51)/51,mode='valid')
env=np.interp(np.arange(length),np.arange(len(small))*480,small).astype('float32');music*=env[:,None]
music[a:a+12000]*=np.linspace(0,1,12000)[:,None];music[-round(2.6*sr):]*=np.linspace(1,0,round(2.6*sr))[:,None]
waves=decode(out.parent/'Waves-JuliusH-Pixabay-8052.mp3',10,70)
for s in plan['shots']:
 if s['clip'] in ['0266','0284']:
  w=fades(waves[:s['frames']*1920].copy(),.3);place(fx,w,s['start']/25,.18 if s['kind']=='ambient' else .08)
pack=Path(r'D:\editing\sfx\Free SFX Pack #1 by Oprelia')
for s in plan['shots']:
 if s['fx']=='ramp':sound=pack/'Whoosh & Swoosh/Normal Swoosh.wav';duration=.34;gain=.065
 elif s['kind']=='photo':sound=pack/'Transitions/Cloth Snap.wav';duration=.18;gain=.10
 elif s['fx']=='name':sound=pack/'Transitions/Small Scrape Transition.wav';duration=.18;gain=.055
 else:continue
 x=decode(sound,0,duration)
 if x is not None:place(fx,fades(x,.035),s['start']/25,gain)
mix=natural+music+fx;peak=float(np.max(np.abs(mix)));gain=min(1,.93/max(peak,.01))
for name,data in [('Cinematic-Voices-and-Opening.wav',natural),('Your-Song-Cinematic-Mix.wav',music),('Cinematic-Sea-and-Accents.wav',fx)]:
 with wave.open(str(out/name),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(data*gain,-1,1)*32767).astype('<i2').tobytes())
(out/'audio-notes.json').write_text(json.dumps(dict(song=str(song),duration=plan['duration'],opening_preserved=179/25,peak_before=peak,gain=gain),indent=2))
print('Cinematic sound mix ready; opening preserved; peak',peak,'gain',gain,flush=True)

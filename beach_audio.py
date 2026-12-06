from pathlib import Path
import json,subprocess,numpy as np,wave
out=Path('beach-vlog').resolve();plan=json.load(open(out/'edit-plan.json'));sr=48000;length=plan['frames']*1920
natural=np.zeros((length,2),np.float32);fx=natural.copy()
def decode(path,start=0,dur=None,af=None):
 cmd=['ffmpeg','-v','error','-ss',str(start),'-i',str(path)]
 if dur is not None:cmd+=['-t',str(dur)]
 if af:cmd+=['-af',af]
 cmd+=['-vn','-ac','2','-ar',str(sr),'-f','f32le','-']
 r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 if r.returncode:return None
 return np.frombuffer(r.stdout,np.float32).reshape(-1,2).copy()
def fades(x,n=.045):
 n=min(round(n*sr),len(x)//2)
 if n:x[:n]*=np.linspace(0,1,n)[:,None];x[-n:]*=np.linspace(1,0,n)[:,None]
 return x
def place(bus,x,start,gain=1):
 if x is None:return
 a=round(start*sr);count=min(len(x),len(bus)-a)
 if count>0:bus[a:a+count]+=x[:count]*gain
for s in plan['shots']:
 if 'path' not in s or s['kind'] in ['teaser','title']:continue
 dialogue=s['kind']=='dialogue'
 af='highpass=f=120,lowpass=f=8500,afftdn=nf=-25:nr=6'
 if dialogue:af+=',loudnorm=I=-18:TP=-2:LRA=9'
 x=decode(s['path'],s['source'],s['duration'],af)
 if x is None:continue
 x=fades(x)
 if not dialogue:
  peak=np.max(np.abs(x));x*=min(1,.25/max(peak,.01))
 place(natural,x,s['start']/25,1 if dialogue else .32)
 print('audio',s['index'],s['clip'],flush=True)
musicfile=Path(r'D:\editing\bk music\78105_662126_662126_Campagna_-_Right_Side_of_the_Bed_-_Master_-_122_Bpm_-_120422_-_EXT_-_2444.mp3')
music=decode(musicfile,0,plan['duration'],'loudnorm=I=-18:TP=-3:LRA=8');assert music is not None
music=music[:length];env=np.ones(length,np.float32)*.78
for s in plan['shots']:
 a=s['start']*1920;b=a+s['frames']*1920
 if s['kind']=='dialogue':env[a:b]=.14
 elif s['kind']=='ambient':env[a:b]=.35
# Smooth ducking prevents abrupt volume jumps around conversations.
small=env[::480];kernel=np.ones(61)/61;small=np.convolve(np.pad(small,(30,30),mode='edge'),kernel,mode='valid')
env=np.interp(np.arange(length),np.arange(len(small))*480,small).astype('float32');music*=env[:,None]
music[:12000]*=np.linspace(0,1,12000)[:,None];music[-144000:]*=np.linspace(1,0,144000)[:,None]
waves=decode(out/'Waves-JuliusH-Pixabay-8052.mp3',12,70);assert waves is not None
for s in plan['shots']:
 if s['clip'] in ['0266','0269','0284'] and s['kind']!='teaser':
  n=s['frames']*1920;w=waves[:n].copy();w=fades(w,.4);place(fx,w,s['start']/25,.25)
whip=decode(r'D:\editing\sfx\Free SFX Pack #1 by Oprelia\Whoosh & Swoosh\Normal Swoosh.wav',0,.45)
for s in plan['shots']:
 if s['kind']=='title' or s['label']=='Casa after dark':place(fx,fades(whip.copy(),.05),max(0,s['start']/25-.12),.13)
snap=decode(r'D:\editing\sfx\Free SFX Pack #1 by Oprelia\Transitions\Cloth Snap.wav',0,.3)
for s in plan['shots']:
 if s['kind']=='photos':place(fx,fades(snap.copy()),s['start']/25,.14)
mix=natural+music+fx;peak=float(np.max(np.abs(mix)));gain=min(1,.93/max(peak,.01))
for name,data in [('Voices-and-Location.wav',natural),('Music-Ducked.wav',music),('Waves-and-Accents.wav',fx)]:
 with wave.open(str(out/name),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(data*gain,-1,1)*32767).astype('<i2').tobytes())
(out/'sound-notes.json').write_text(json.dumps(dict(music=str(musicfile),waves='JuliusH — Sandy Beach Calm Waves, Pixabay 8052',peak_before=peak,master_gain=gain,dialogue='Original Darija retained; no speculative subtitles',duration=plan['duration']),indent=2))
print('Sound mix ready',plan['duration'],'seconds; peak',peak,'gain',gain,flush=True)

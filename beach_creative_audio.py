from pathlib import Path
import json,subprocess,numpy as np,wave
out=Path('beach-vlog/creative').resolve();plan=json.load(open(out/'plan.json'));sr=48000;length=plan['frames']*1920
natural=np.zeros((length,2),np.float32);fx=natural.copy()
helpers=Path('beach_audio.py').read_text();exec(helpers[helpers.index('def decode'):helpers.index("for s in plan['shots']:")])
for s in plan['shots']:
 if 'path' not in s or s['fx'] in ['cutout','title']:continue
 dialogue=s['kind']=='dialogue'
 af='highpass=f=120,lowpass=f=8500,afftdn=nf=-25:nr=6'
 if dialogue:af+=',loudnorm=I=-17:TP=-2:LRA=9'
 x=decode(s['path'],s['source'],s['duration'],af)
 if x is None:continue
 x=fades(x)
 if not dialogue:
  peak=np.max(np.abs(x));x*=min(1,.20/max(peak,.01))
 place(natural,x,s['start']/25,1 if dialogue else .22)
song=json.load(open(out/'song-analysis.json'));raw=decode(song['path'],0,None,'loudnorm=I=-16:TP=-2:LRA=9');assert raw is not None
period=120*60/plan['bpm'];loop=raw[:round(period*sr)].copy()
# Three complete beat-grid blocks keep the supplied song as the only music.
for j in range(3):
 place(fx,np.zeros((1,2),np.float32),0)
music=np.zeros_like(natural);delay=round(.24*sr)
repeated=np.tile(loop,(3,1));music[delay:]=repeated[:length-delay]
env=np.ones(length,np.float32)*.88
for s in plan['shots']:
 a=s['start']*1920;b=a+s['frames']*1920
 if s['kind']=='dialogue':env[a:b]=.27
 elif s['kind']=='ambient':env[a:b]=.55
small=env[::480];small=np.convolve(np.pad(small,(18,18),mode='edge'),np.ones(37)/37,mode='valid')
env=np.interp(np.arange(length),np.arange(len(small))*480,small).astype('float32');music*=env[:,None]
music[-round(2.2*sr):]*=np.linspace(1,0,round(2.2*sr))[:,None]
waves=decode(out.parent/'Waves-JuliusH-Pixabay-8052.mp3',18,40)
for s in plan['shots']:
 if s['clip'] in ['0266','0284'] and s['fx'] not in ['title']:
  w=fades(waves[:s['frames']*1920].copy(),.2);place(fx,w,s['start']/25,.18)
pack=Path(r'D:\editing\sfx\Free SFX Pack #1 by Oprelia')
sounds={
 'cutout':(pack/'Transitions/Cloth Snap.wav',.20,.16),
 'photo':(pack/'Transitions/Cloth Snap.wav',.16,.12),
 'title':(pack/'Whoosh & Swoosh/Riser Swoosh.wav',.55,.10),
 'whip':(pack/'Whoosh & Swoosh/Normal Swoosh.wav',.25,.12),
 'ramp':(pack/'Whoosh & Swoosh/Throw like Swoosh.mp3',.28,.10),
 'split':(pack/'Transitions/Small Scrape Transition.wav',.16,.06)}
for s in plan['shots']:
 if s['fx'] in sounds:
  path,dur,gain=sounds[s['fx']];x=decode(path,0,dur)
  if x is not None:place(fx,fades(x,.025),max(0,s['start']/25-(.14 if s['fx']=='title' else 0)),gain)
mix=natural+music+fx;peak=float(np.max(np.abs(mix)));gain=min(1,.92/max(peak,.01))
for name,data in [('Creative-Voices.wav',natural),('Your-Song-Beat-Edit.wav',music),('Creative-Waves-and-SFX.wav',fx)]:
 with wave.open(str(out/name),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(data*gain,-1,1)*32767).astype('<i2').tobytes())
(out/'sound-check.json').write_text(json.dumps(dict(song=song['path'],bpm=plan['bpm'],duration=plan['duration'],music_delay=.24,loop_period=period,peak_before=peak,master_gain=gain),indent=2))
print('Supplied song + original voices + varied accents ready; peak',peak,'gain',gain,flush=True)

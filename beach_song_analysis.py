from pathlib import Path
import librosa,numpy as np,json,subprocess
out=Path('beach-vlog/creative');out.mkdir(exist_ok=True)
src=next(Path(r'C:\Users\HELIOS NEO 16\Downloads').glob("Find 'i know every think aboutnu'*.mp3"))
y,sr=librosa.load(src,sr=22050);tempo,b=librosa.beat.beat_track(y=y,sr=sr);bt=librosa.frames_to_time(b,sr=sr)
on=librosa.onset.onset_detect(y=y,sr=sr,units='time');rms=librosa.feature.rms(y=y)[0];rt=librosa.frames_to_time(np.arange(len(rms)),sr=sr)
data=dict(path=str(src),duration=len(y)/sr,tempo=float(tempo[0]),beats=bt.tolist(),onsets=on.tolist(),energy=[dict(time=float(t),rms=float(v)) for t,v in zip(rt[::43],rms[::43])])
(out/'song-analysis.json').write_text(json.dumps(data,indent=2))
print('Song',len(y)/sr,'seconds; BPM',tempo,'first beats',bt[:20],flush=True)
subprocess.run(['ffmpeg','-v','error','-y','-i',str(src),'-t','28','-ar','16000','-ac','1',str(out/'song-listen.wav')],check=True)

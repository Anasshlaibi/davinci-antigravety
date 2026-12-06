import subprocess,json
from pathlib import Path
import librosa,numpy as np
path=Path(r'C:\Users\HELIOS NEO 16\Downloads\To the left to the right.mp4')
y=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',str(path),'-ar','22050','-ac','1','-f','f32le','-'],stdout=subprocess.PIPE,check=True).stdout,np.float32)
sr=22050;hop=128
env=librosa.onset.onset_strength(y=y,sr=sr,hop_length=hop)
tempo,beats=librosa.beat.beat_track(onset_envelope=env,sr=sr,hop_length=hop,trim=False,start_bpm=140)
onsets=librosa.onset.onset_detect(onset_envelope=env,sr=sr,hop_length=hop,units='time',backtrack=False)
result={'tempo':float(np.asarray(tempo).ravel()[0]),'beat_times':librosa.frames_to_time(beats,sr=sr,hop_length=hop).tolist(),'onsets':onsets.tolist()}
Path('photos-fashion/source-review/sync-evidence.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)

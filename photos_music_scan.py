import subprocess,json
from pathlib import Path
import numpy as np
from scipy.signal import find_peaks
root=Path('D:/editing/bk music')
names=['VoidBeatss - Mamaflex 007 No Master ( Beat ).mp3','quietshadow - EGO (Official video).mp3','Epic Inspirational Hip-Hop by Infraction [No Copyright Music]  Motivation.mp3','Limitless.mp3']
results=[]
for name in names:
 path=root/name
 if not path.exists():continue
 meta=json.loads(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration:format_tags=title,artist,genre','-of','json',str(path)],capture_output=True,text=True,check=True).stdout)
 raw=subprocess.run(['ffmpeg','-v','error','-i',str(path),'-t','100','-ar','11025','-ac','1','-f','f32le','-'],stdout=subprocess.PIPE,check=True).stdout
 x=np.frombuffer(raw,np.float32);hop=220;window=1024
 frames=np.lib.stride_tricks.sliding_window_view(x,window)[::hop]
 spec=np.abs(np.fft.rfft(frames*np.hanning(window),axis=1));flux=np.maximum(np.diff(spec,axis=0),0).sum(axis=1);flux=np.r_[0,flux]
 rms=np.sqrt(np.mean(frames**2,axis=1));low=spec[:,:18].sum(axis=1)
 peaks,_=find_peaks(flux,distance=12,prominence=np.max(flux)*.07)
 strongest=sorted([int(i) for i in peaks if 8<i*hop/11025<65],key=lambda i:float(flux[i]),reverse=True)[:10]
 corr=np.correlate(flux-flux.mean(),flux-flux.mean(),'full')[len(flux)-1:]
 lo=int(60/170*11025/hop);hi=int(60/70*11025/hop)
 period=lo+int(np.argmax(corr[lo:hi]));tempo=60/(period*hop/11025)
 results.append({'name':name,'meta':meta['format'],'bpm_estimate':round(tempo,1),'strong_hits_seconds':[round(i*hop/11025,3) for i in strongest],'rms':round(float(np.sqrt(np.mean(x*x))),4)})
print(json.dumps(results,indent=2))
Path('photos-fashion/v2/music-candidates.json').write_text(json.dumps(results,indent=2))

exec(open('inspect_smile.py').read().split('report=')[0])
import subprocess,wave,numpy as np
from scipy.signal import butter,sosfilt
assert p.GetName()=='photos' and t.GetName()=='Town Team - Working Copy - Before White Frame Update'
base=t.GetStartFrame(); video=[(tr,i.GetName(),i.GetStart(),i.GetEnd()) for tr in range(1,t.GetTrackCount('video')+1) for i in t.GetItemListInTrack('video',tr)]
main=t.GetItemListInTrack('video',1);end=max(i.GetEnd() for i in main);total=end-base
assert total==477 and main[1].GetStart()-base==146
old=[i for i in t.GetItemListInTrack('audio',2) if 'WAYNE' in i.GetName()];assert len(old)==1
fx=[(i.GetName(),i.GetStart(),i.GetEnd(),i.GetLeftOffset()) for i in t.GetItemListInTrack('audio',3)]
assert r.GetProjectManager().SaveProject();backup=t.DuplicateTimeline('Town Team - Before Combustible Music');assert backup;assert p.SetCurrentTimeline(t)
out=Path('photos-fashion/combustible').resolve();sr=48000;drop=146*1920;length=total*1920;source_drop=55.05451247
raw=subprocess.run(['ffmpeg','-v','error','-ss',str(source_drop-146/25),'-i',str(out/'Sport-Promo-Beat-Combustible.mp3'),'-t',str(total/25),'-ar',str(sr),'-ac','2','-f','f32le','-'],stdout=subprocess.PIPE,check=True).stdout
x=np.frombuffer(raw,np.float32).reshape(-1,2).copy();assert len(x)>=length;x=x[:length]
intro=sosfilt(butter(3,700,fs=sr,output='sos'),x[:drop],axis=0)*.19
intro[:int(.15*sr)]*=np.linspace(0,1,int(.15*sr))[:,None]
x[:drop]=intro
x[-int(.5*sr):]*=np.linspace(1,0,int(.5*sr))[:,None]
x*=.78/max(float(np.max(np.abs(x))),.01)
audiofile=out/'Combustible-55s-Photo-Drop.wav'
with wave.open(str(audiofile),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes())
m=p.GetMediaPool().ImportMedia([str(audiofile)])[0];assert m
assert t.DeleteClips(old,False)
added=p.GetMediaPool().AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=total,recordFrame=base,mediaType=2,trackIndex=2)])
assert added and added[0].GetDuration()==total
assert video==[(tr,i.GetName(),i.GetStart(),i.GetEnd()) for tr in range(1,t.GetTrackCount('video')+1) for i in t.GetItemListInTrack('video',tr)]
assert fx==[(i.GetName(),i.GetStart(),i.GetEnd(),i.GetLeftOffset()) for i in t.GetItemListInTrack('audio',3)]
t.AddMarker(146,'Orange','COMBUSTIBLE DROP — source 0:55.05','Music rises for first photo; original visual edit preserved',1)
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')
print('Replaced main WAYNE music. 55.05s beat aligned to first photo at 5.84s. Visuals and sound effects preserved. Main video 19.08s.',flush=True)

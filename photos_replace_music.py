exec(open('inspect_smile.py').read().split('report=')[0])
import subprocess,numpy as np,wave
assert p.GetName()=='photos' and t.GetName()=='Town Team - White Prints and Sound Design - V2'
assert not p.IsRenderingInProgress()
out=Path('photos-fashion/v2').resolve();sr=48000
source=Path(r'D:\editing\bk music\quietshadow - EGO (Official video).mp3')
ratio=100/103.359375;anchor=20.37623583;offset=anchor-3.6*ratio
raw=subprocess.run(['ffmpeg','-v','error','-ss',str(offset),'-i',str(source),'-af',f'atempo={ratio},loudnorm=I=-16:TP=-5:LRA=8','-t','24','-ar',str(sr),'-ac','2','-f','f32le','-'],stdout=subprocess.PIPE,check=True).stdout
music=np.frombuffer(raw,np.float32).reshape(-1,2).copy()
assert len(music)==24*sr,len(music)
music[:int(.25*sr)]*=np.linspace(0,1,int(.25*sr))[:,None]
for at in [3.6,8.4,11.4,11.56,11.72,11.88,13.8,16.2,18.6,21]:
 start=round((at-.02)*sr);length=int(.18*sr)
 music[start:start+length]*=(.78+.22*np.linspace(0,1,length))[:,None]
music[-int(.85*sr):]*=np.linspace(1,0,int(.85*sr))[:,None]
path=out/'EGO-Selected-and-Mixed-24s.wav'
with wave.open(str(path),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(music,-.99,.99)*32767).astype('<i2').tobytes())
original=t;t=original.DuplicateTimeline('Town Team - White Prints - EGO Music');assert t;assert p.SetCurrentTimeline(t)
t.SetTrackLock('audio',1,False);items=t.GetItemListInTrack('audio',1);assert len(items)==1
assert t.DeleteClips(items,False)
media=p.GetMediaPool().ImportMedia([str(path)])[0]
result=p.GetMediaPool().AppendToTimeline([dict(mediaPoolItem=media,startFrame=0,endFrame=600,recordFrame=t.GetStartFrame(),mediaType=2,trackIndex=1)])
assert result and result[0] and result[0].GetDuration()==600
t.SetTrackName('audio',1,'quietshadow — EGO / selected music')
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')
(out/'selected-music.json').write_text(json.dumps({'source':str(source),'source_in_seconds':offset,'tempo_ratio':ratio,'target_bpm':100,'main_photo_hit_seconds':3.6,'mixed_file':str(path)},indent=2))
print('New music applied; photo edit and sound effects preserved',flush=True)

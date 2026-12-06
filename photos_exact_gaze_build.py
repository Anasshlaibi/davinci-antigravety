exec(open('inspect_smile.py').read().split('report=')[0])
import numpy as np,subprocess,wave
assert p.GetName()=='photos' and t.GetName()=='Town Team - Full Source Selects - Audio Synced'
assert not p.IsRenderingInProgress()
old=t;mp=p.GetMediaPool();out=Path('photos-fashion/exact-gaze').resolve();olditems=old.GetItemListInTrack('video',1)
music_before=[(tr,i.GetStart(),i.GetEnd(),i.GetLeftOffset()) for tr in range(1,old.GetTrackCount('audio')+1) for i in old.GetItemListInTrack('audio',tr) if i.GetName()=='Trend-Reference-Music.wav']
fx_source=next(i.GetMediaPoolItem().GetClipProperty('File Path') for tr in range(1,old.GetTrackCount('audio')+1) for i in old.GetItemListInTrack('audio',tr) if i.GetName()=='Trend-Camera-Paper-Accents.wav')
raw=subprocess.run(['ffmpeg','-v','error','-i',fx_source,'-ac','2','-ar','48000','-f','f32le','-'],stdout=subprocess.PIPE,check=True).stdout
x=np.frombuffer(raw,np.float32).reshape(-1,2);fx=np.zeros((427*1920,2),np.float32)
for src,end,target in [(0,12,0),(57,220,12),(195,448,174)]:fx[target*1920:(target+end-src)*1920]+=x[src*1920:end*1920]
fx[174*1920:175*1920]*=.5
fx[-9600:]*=np.linspace(1,0,9600)[:,None]
fx_path=out/'Effects-Aligned-to-Your-Music-Edit.wav'
with wave.open(str(fx_path),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(48000);w.writeframes((np.clip(fx,-.98,.98)*32767).astype('<i2').tobytes())
t=old.DuplicateTimeline('Town Team - Exact Left Right Gaze Sequence');assert t;assert p.SetCurrentTimeline(t)
assert t.DeleteClips(t.GetItemListInTrack('video',1),False)
for tr in range(1,t.GetTrackCount('audio')+1):
 effects=[i for i in t.GetItemListInTrack('audio',tr) if i.GetName()=='Trend-Camera-Paper-Accents.wav']
 if effects:t.SetTrackLock('audio',tr,False);assert t.DeleteClips(effects,False)
base=t.GetStartFrame();cursor=base;media={};edits=[]
def add(path,frames,offset=0):
 global cursor
 path=str(Path(path).resolve())
 if path not in media:media[path]=mp.ImportMedia([path])[0]
 fps=float(media[path].GetClipProperty('FPS'))
 result=mp.AppendToTimeline([dict(mediaPoolItem=media[path],startFrame=round(offset*fps/25),endFrame=round((offset+frames)*fps/25),recordFrame=cursor,mediaType=1,trackIndex=1)])
 assert result and result[0];i=result[0];assert i.GetDuration()==frames,(path,i.GetDuration(),frames)
 i.SetProperty('Scaling',3);edits.append(dict(path=path,start=cursor-base,frames=frames));cursor+=frames;return i
def copy_shot(source,frames):
 i=add(source.GetMediaPoolItem().GetClipProperty('File Path'),frames,source.GetLeftOffset())
 for key in ['ZoomX','ZoomY','Pan','Tilt','RotationAngle']:i.SetProperty(key,source.GetProperty()[key])
 source.CopyGrades([i]);return i
copy_shot(olditems[0],12)
copy_shot(next(i for i in olditems if i.GetStart()-old.GetStartFrame()==57),18)
for n,frames in [(4741,13),(4732,10),(4741,11),(4732,11),(4739,9),(4738,12),(4755,8)]:add(out/f'Gaze-{n}.mp4',frames)
assert cursor-base==104
for n in range(4950,4968):add(Path('photos-fashion/v2')/f'Frames-{n}.mp4',2)
assert cursor-base==140
hero=add('photos-fashion/source-review/update/New-Hero-4867.mp4',20)
assert hero.ImportFusionComp(str(Path('photos-fashion/source-review/update/New-Subject-White-Flash.comp').resolve()));assert hero.LoadFusionCompByName(hero.GetFusionCompNameList()[-1])
for n,frames in [(4822,24),(4865,22),(4944,22)]:add(out/f'Gaze-{n}.mp4',frames)
assert cursor-base==228
add('photos-fashion/source-review/update/White-Editorial-Contact-Sheet.mp4',58)
add(out/'Gaze-4941.mp4',20)
cap=add('photos-fashion/trend/Hero-4860.mp4',16)
assert cap.ImportFusionComp(str(Path('photos-fashion/trend/White-Silhouette-1.comp').resolve()));assert cap.LoadFusionCompByName(cap.GetFusionCompNameList()[-1])
for n in range(4882,4898):add(Path('photos-fashion/v2')/f'Frames-{n}.mp4',2)
add('photos-fashion/v2/Frames-4897.mp4',2)
add(out/'Gaze-4864.mp4',11)
add('photos-fashion/trend/Trend-Town-Team-End.mp4',60)
assert cursor-base==427
while t.GetTrackCount('audio')<3:assert t.AddTrack('audio','stereo')
m=mp.ImportMedia([str(fx_path)])[0]
mp.AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=427,recordFrame=base,mediaType=2,trackIndex=3)])
t.SetTrackName('audio',3,'SFX aligned to your edited music')
music_after=[(tr,i.GetStart(),i.GetEnd(),i.GetLeftOffset()) for tr in range(1,t.GetTrackCount('audio')+1) for i in t.GetItemListInTrack('audio',tr) if i.GetName()=='Trend-Reference-Music.wav']
assert music_before==music_after
for frame in list((t.GetMarkers() or {}).keys()):t.DeleteMarkerAtFrame(frame)
for frame,name,n in [(30,'LOOK LEFT',4741),(43,'LOOK RIGHT',4732),(53,'LOOK LEFT',4741),(64,'LOOK RIGHT',4732),(75,'FACE CAMERA / FULL',4739),(84,'FACE CAMERA / MID',4738),(96,'FACE CAMERA / CLOSE',4755),(104,'WALK TOWARD CAMERA',4950)]:t.AddMarker(frame,'Pink',name,f'DSC_{n}.JPG',1)
(out/'edit-plan.json').write_text(json.dumps(dict(timeline=t.GetName(),frames=427,fps=25,music_preserved=True,edits=edits),indent=2))
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')
print('Exact gaze sequence saved; your music edits preserved',flush=True)

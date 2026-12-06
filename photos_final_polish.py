exec(open('inspect_smile.py').read().split('report=')[0])
import subprocess,wave,numpy as np
assert p.GetName()=='photos' and t.GetName()=='Town Team - Your Previous Edit - Working Copy'
assert not p.IsRenderingInProgress()
working=t;backup=t.DuplicateTimeline('Town Team - Before Final Balance and Sync');assert backup;assert p.SetCurrentTimeline(working)
out=Path('photos-fashion/final-polish').resolve();out.mkdir(exist_ok=True);base=t.GetStartFrame()
video=t.GetItemListInTrack('video',1);timing=[(i.GetName(),i.GetStart(),i.GetEnd()) for i in video];restored=0
for item in video:
 if not item.GetFusionCompCount():continue
 c=item.GetFusionCompByIndex(item.GetFusionCompCount())
 resize=c.FindTool('PhotoInWhiteFrame')
 if not resize:continue
 original=resize.Input.GetConnectedOutput().GetTool();assert original
 props=item.GetProperty();restore_zoom=1.0
 if original.GetAttrs()['TOOLS_Name']=='PreserveYourPhotoCrop':
  restore_zoom=original.GetInput('Size');original=original.Input.GetConnectedOutput().GetTool()
 c.Lock()
 try:assert c.FindTool('MediaOut1').ConnectInput('Input',original)
 finally:c.Unlock()
 path=str(out/f'Full-Frame-{item.GetStart()}.comp');assert item.ExportFusionComp(path,item.GetFusionCompCount())
 assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
 item.SetProperty('ZoomX',float(restore_zoom));item.SetProperty('ZoomY',float(restore_zoom));restored+=1
assert timing==[(i.GetName(),i.GetStart(),i.GetEnd()) for i in t.GetItemListInTrack('video',1)]
end=max(i.GetEnd() for i in video);total=end-base;assert total==445,total
music=[];fxitems=[]
for track in range(1,t.GetTrackCount('audio')+1):
 t.SetTrackLock('audio',track,False)
 for i in t.GetItemListInTrack('audio',track):
  if i.GetName()=='Trend-Reference-Music.wav':music.append(dict(track=track,media=i.GetMediaPoolItem(),start=i.GetStart()-base,offset=i.GetLeftOffset(),frames=i.GetDuration(),item=i))
  elif i.GetName()=='Trend-Camera-Paper-Accents.wav':fxitems.append(i)
assert len(music)==4 and len(fxitems)==2
assert t.DeleteClips([e['item'] for e in music],False)
for e in music:
 pos=e['start']+45;dur=min(e['frames'],total-pos)
 if dur<=0:continue
 result=p.GetMediaPool().AppendToTimeline([dict(mediaPoolItem=e['media'],startFrame=e['offset'],endFrame=e['offset']+dur,recordFrame=base+pos,mediaType=2,trackIndex=e['track'])])
 assert result and result[0] and result[0].GetStart()==base+pos and result[0].GetDuration()==dur
source=fxitems[0].GetMediaPoolItem().GetClipProperty('File Path')
raw=subprocess.run(['ffmpeg','-v','error','-i',source,'-ac','2','-ar','48000','-f','f32le','-'],stdout=subprocess.PIPE,check=True).stdout
x=np.frombuffer(raw,np.float32).reshape(-1,2);fx=np.concatenate([x[:182*1920],x[185*1920:448*1920]])
assert len(fx)==total*1920
fx[-9600:]*=np.linspace(1,0,9600)[:,None]
fx_path=out/'Final-SFX-Aligned-To-Your-Trims.wav'
with wave.open(str(fx_path),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(48000);w.writeframes((np.clip(fx,-.98,.98)*32767).astype('<i2').tobytes())
assert t.DeleteClips(fxitems,False)
media=p.GetMediaPool().ImportMedia([str(fx_path)])[0]
result=p.GetMediaPool().AppendToTimeline([dict(mediaPoolItem=media,startFrame=0,endFrame=total,recordFrame=base,mediaType=2,trackIndex=3)])
assert result and result[0] and result[0].GetDuration()==total
assert t.GetEndFrame()==end
for frame in list((t.GetMarkers() or {}).keys()):t.DeleteMarkerAtFrame(frame)
for frame,name,dur in [(75,'LOOK LEFT — white card',10),(85,'LOOK RIGHT — white card',10),(182,'FULL FRAME / SILHOUETTE REVEAL',20),(202,'MOVING PHOTO FRAMES',44),(246,'WHITE CONTACT SHEET',58),(304,'HERO PHOTO — your crop',20),(340,'FULL FRAME WALK',34),(385,'TOWN TEAM ENDING',60)]:t.AddMarker(frame,'Orange',name,'',dur)
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')
print('Restored full-frame treatment on',restored,'clips; retained user video cuts; music aligned; duration',total/25,flush=True)

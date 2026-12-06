import subprocess,json
exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 151' and t.GetName()=='Iris - Modular Animations - Refined'
out=Path('iris-review/logo-outro').resolve();mp=p.GetMediaPool();base=t.GetStartFrame()
items=t.GetItemListInTrack('video',2);old=items[-1];carrier=items[-2].GetMediaPoolItem()
assert old.GetName()=='Iris-Official-Logo.png';assert t.DeleteClips([old],False)
item=mp.AppendToTimeline([dict(mediaPoolItem=carrier,startFrame=0,endFrame=97,recordFrame=base+1314,mediaType=1,trackIndex=2)])[0]
assert item.GetDuration()==97
assert item.ImportFusionComp(str(out/'Iris-Logo-Pop-Outro.comp'));assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
c=item.GetFusionCompByIndex(item.GetFusionCompCount());c.Lock()
try:
 logo=c.AddTool('Loader');logo.SetAttrs({'TOOLS_Name':'OFFICIAL_IRIS_LOGO'});logo.SetInput('Clip',str(out/'Iris-Official-Logo.png'))
 c.FindTool('EDIT_LOGO_POSITION_AND_POP').ConnectInput('Foreground',logo)
finally:c.Unlock()
path=str(out/'Iris-Logo-Pop-Final.comp');assert item.ExportFusionComp(path,item.GetFusionCompCount());assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1]);item.SetClipColor('Orange')
# The chosen music is retained, trimmed to picture, and faded at the outro.
music=t.GetItemListInTrack('audio',4)[0];source=music.GetMediaPoolItem().GetClipProperty('File Path');offset=music.GetLeftOffset()/50
finalmusic=out/'Chosen-Music-Logo-Ending.wav'
subprocess.run(['ffmpeg','-v','error','-y','-ss',str(offset),'-i',source,'-t','28.22','-vn','-af','loudnorm=I=-30:TP=-9:LRA=6,afade=t=in:st=0:d=0.35,afade=t=out:st=26.7:d=1.52','-ar','48000','-ac','2','-c:a','pcm_s24le',str(finalmusic)],check=True)
assert t.DeleteClips([music],False);m=mp.ImportMedia([str(finalmusic)])[0]
newmusic=mp.AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=1411,recordFrame=base,mediaType=2,trackIndex=4)])[0]
t.SetTrackName('audio',4,'MUSIC / chosen track / fades with logo')
(out/'outro-changes.json').write_text(json.dumps(dict(logo_start=26.28,logo_end=28.22,music_source=source,music_source_offset=offset,music_end=28.22,video_exported=False),indent=2),encoding='utf8')
t.SetCurrentTimecode('01:00:27:00');r.OpenPage('edit');assert r.GetProjectManager().SaveProject()
print('Picture and timeline end',t.GetEndFrame()-base,'logo frames',item.GetDuration(),'music frames',newmusic.GetDuration())

exec(open('inspect_smile.py').read().split('report=')[0])
import subprocess
assert p.GetName()=='Untitled Project 143'
assert t.GetName()=='Lead With Impact - Animated WHY and IMPACT'
assert not p.IsRenderingInProgress()
out=Path('lwi-revision').resolve();old=t;base=old.GetStartFrame();mp=p.GetMediaPool()
v1=old.GetItemListInTrack('video',1);v2=old.GetItemListInTrack('video',2)
assert len(v2)==3
records=[(i,i.GetMediaPoolItem(),i.GetLeftOffset(),i.GetDuration(),i.GetStart(),i.GetEnd()) for i in v1]
comps=[]
for j,i in enumerate(v2):
 path=str(out/f'more-footage-caption-{j}.comp');assert i.ExportFusionComp(path,i.GetFusionCompCount());comps.append((path,i.GetStart(),i.GetDuration()))
for source,target,seconds in [('WHY-Animated.mp4','WHY-3s.mp4',6.92),('IMPACT-Animated.mp4','IMPACT-3s.mp4',6),('Thank-You-4s.mp4','Thank-You-3s.mp4',4)]:
 subprocess.run(['ffmpeg','-v','error','-y','-i',str(out/source),'-an','-vf',f'setpts={3/seconds}*PTS,fps=50','-frames:v','150','-c:v','libx264','-preset','fast','-crf','17',str(out/target)],check=True)
data=json.loads(Path('smile-inspect.json').read_text());shots=data['tracks'][0]['items'][1:-1]
extra=[[(38,70),(87,61)],[(34,62),(39,74)],[(101,134)]]
original_media=v1[1].GetMediaPoolItem()
t=old.DuplicateTimeline('Lead With Impact - More Footage - Short Titles');assert t
assert p.SetCurrentTimeline(t)
allitems=[]
for typ in ['video','audio']:
 for tr in range(1,t.GetTrackCount(typ)+1):allitems.extend(t.GetItemListInTrack(typ,tr) or [])
assert t.DeleteClips(allitems,False)
def add(m,offset,dur,pos,track=1,kind=1):
 result=mp.AppendToTimeline([dict(mediaPoolItem=m,startFrame=offset,endFrame=offset+dur,recordFrame=pos,trackIndex=track,mediaType=kind)])
 assert result and result[0].GetDuration()==dur
 return result[0]
media={n:mp.ImportMedia([str(out/n)])[0] for n in ['WHY-3s.mp4','IMPACT-3s.mp4','Thank-You-3s.mp4']}
cursor=base;mapping=[]
for index,(orig,m,offset,dur,start,end) in enumerate(records):
 mapping.append((start,end,cursor))
 if index==0:m=media['WHY-3s.mp4'];offset=0;dur=150
 elif index==len(records)-2:m=media['IMPACT-3s.mp4'];offset=0;dur=150
 elif index==len(records)-1:m=media['Thank-You-3s.mp4'];offset=0;dur=150
 item=add(m,offset,dur,cursor);cursor+=dur
 if 0<index<len(records)-2:orig.GetNodeGraph().GetNumNodes();orig.CopyGrades([item])
 for j,cap in enumerate(v2):
  if end==cap.GetEnd():
   for idx,length in extra[j]:
    shot=shots[idx];assert length<=shot['duration']
    add(original_media,shot['start']-180000,length,cursor);cursor+=length
for j,(path,start,duration) in enumerate(comps):
 segment=next(x for x in mapping if x[0]<=start<x[1])
 pos=segment[2]+start-segment[0]
 item=add(original_media,0,duration+sum(n for _,n in extra[j]),pos,2)
 assert item.ImportFusionComp(path);assert item.LoadFusionCompByName(item.GetFusionCompNameList()[-1])
total=cursor-base
music=out/'Music-More-Footage.wav'
subprocess.run(['ffmpeg','-v','error','-y','-i',r'C:\Users\HELIOS NEO 16\Downloads\WhatsApp Audio 2026-10-22 at 20.06.08.aac','-t',str(total/50),'-af',f'afade=t=in:st=0:d=0.6,afade=t=out:st={total/50-3}:d=3','-ar','48000','-c:a','pcm_s24le',str(music)],check=True)
add(mp.ImportMedia([str(music)])[0],0,total,base,kind=2)
for frame in list((t.GetMarkers() or {}).keys()):t.DeleteMarkerAtFrame(frame)
for j,i in enumerate(t.GetItemListInTrack('video',2)):t.AddMarker(i.GetStart()-base,'Pink',['CONNECT','GROW','INSPIRE'][j],'',i.GetDuration())
t.AddMarker(0,'Blue','WHY — 3 seconds','',150)
t.AddMarker(total-300,'Blue','IMPACT — 3 seconds','',150)
t.AddMarker(total-150,'Blue','THANK YOU — 3 seconds','',150)
assert t.GetEndFrame()-base==total and 2250<=total<=3000
assert r.GetProjectManager().SaveProject();r.OpenPage('edit')
print('Finished',total/50,'seconds; added',sum(n for group in extra for _,n in group)/50,'seconds of footage',flush=True)

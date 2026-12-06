exec(open('inspect_smile.py').read().split('report=')[0])
import subprocess,concurrent.futures
assert p.GetName()=='Untitled Project 143'
assert t.GetName()=='Lead With Impact - Story Revision - 58s'
assert not p.IsRenderingInProgress()
out=Path('lwi-revision').resolve()
old=t;items=old.GetItemListInTrack('video',1);base=old.GetStartFrame()
assert items[1].GetName()=='WHY.mp4' and items[-2].GetName()=='IMPACT.mp4'
intro_frames=items[1].GetEnd()-base
impact_start=items[-2].GetStart();impact_frames=300
end_frames=items[-1].GetDuration();assert end_frames<=200
total=impact_start-base+impact_frames+end_frames
def build(args):
 name,src,frames=args
 # Animate the supplied complete artwork, leaving its branding and typography intact.
 vf=f"scale=3840:2160,zoompan=z='1+0.03*pow(1-on/{frames-1},3)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1920x1080:fps=50,fade=t=in:st=0:d=0.4,fade=t=out:st={(frames-15)/50}:d=0.3,setsar=1"
 subprocess.run(['ffmpeg','-v','error','-y','-i',src,'-vf',vf,'-frames:v',str(frames),'-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p',str(out/name)],check=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool:
 list(pool.map(build,[('WHY-Animated.mp4',r'C:\Users\HELIOS NEO 16\Downloads\WhatsApp Image 2026-10-26 at 13.29.41.jpeg',intro_frames),('IMPACT-Animated.mp4',r'C:\Users\HELIOS NEO 16\Downloads\WhatsApp Image 2026-10-26 at 13.29.42.jpeg',impact_frames)]))
music=out/'Music-Animated-Bookends.wav'
subprocess.run(['ffmpeg','-v','error','-y','-i',r'C:\Users\HELIOS NEO 16\Downloads\WhatsApp Audio 2026-10-22 at 20.06.08.aac','-t',str(total/50),'-af',f'afade=t=in:st=0:d=1,afade=t=out:st={total/50-4}:d=4','-ar','48000','-c:a','pcm_s24le',str(music)],check=True)
t=old.DuplicateTimeline('Lead With Impact - Animated WHY and IMPACT');assert t
assert p.SetCurrentTimeline(t)
items=t.GetItemListInTrack('video',1)
outro_media=items[-1].GetMediaPoolItem();outro_offset=items[-1].GetLeftOffset()
assert t.DeleteClips([items[0],items[1],items[-2],items[-1]],False)
mp=p.GetMediaPool()
def add(m,offset,duration,record,kind=1):
 result=mp.AppendToTimeline([dict(mediaPoolItem=m,startFrame=offset,endFrame=offset+duration,mediaType=kind,trackIndex=1,recordFrame=record)])
 assert result and result[0].GetDuration()==duration
why=mp.ImportMedia([str(out/'WHY-Animated.mp4')])[0]
impact=mp.ImportMedia([str(out/'IMPACT-Animated.mp4')])[0]
add(why,0,intro_frames,base)
add(impact,0,impact_frames,impact_start)
add(outro_media,outro_offset,end_frames,impact_start+impact_frames)
audio=t.GetItemListInTrack('audio',1)
assert len(audio)==1 and audio[0].GetName()=='Music-58s.wav'
assert t.DeleteClips(audio,False)
add(mp.ImportMedia([str(music)])[0],0,total,base,2)
# Replace stale chapter markers without changing edit points or caption timing.
for frame in list((t.GetMarkers() or {}).keys()):t.DeleteMarkerAtFrame(frame)
t.AddMarker(0,'Blue','WHY — animated opening','Replaces the previous opening card',intro_frames)
for i,it in enumerate(t.GetItemListInTrack('video',2)):
 t.AddMarker(it.GetStart()-base,'Pink',['CONNECT','GROW','INSPIRE'][i],'',it.GetDuration())
t.AddMarker(impact_start-base,'Blue','IMPACT — animated','Our Ambition?',impact_frames)
t.AddMarker(impact_start-base+impact_frames,'Blue','THANK YOU','',end_frames)
assert t.GetEndFrame()-base==total
assert r.GetProjectManager().SaveProject()
t.SetCurrentTimecode('01:00:02:00');r.OpenPage('edit')
print('Saved',t.GetName(),'seconds',total/50,flush=True)

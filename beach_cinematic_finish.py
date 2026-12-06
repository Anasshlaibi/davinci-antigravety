from pathlib import Path
import json,subprocess
out=Path('beach-vlog/cinematic').resolve();plan=json.load(open(out/'plan.json'));replacements=[]
for i in [13,32,33]:
 s=plan['shots'][i];dst=out/'assets'/f'final-{i}-conversation.mp4'
 graph="[0:v]split=2[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=45,eq=brightness=-0.14:saturation=0.8[bg];[b]scale=1040:-2,setsar=1,pad=iw+12:ih+12:6:6:color=white[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,eq=contrast=1.025:saturation=1.01,setsar=1[v]"
 subprocess.run(['ffmpeg','-v','error','-y','-ss',str(s['source']),'-i',s['path'],'-filter_complex',graph,'-map','[v]','-an','-r','25','-frames:v',str(s['frames']),'-c:v','h264_nvenc','-cq','18',str(dst)],check=True)
 replacements.append((s['asset'],dst))
s=plan['shots'][38];dst=out/'assets'/'final-38-night-conversation.mp4'
cover=out/'assets'/plan['shots'][23]['asset']
graph="[1:v]setpts=PTS-STARTPTS+1/TB[c];[0:v][c]overlay=0:0:enable='between(t,1,4.8)':eof_action=pass[v]"
subprocess.run(['ffmpeg','-v','error','-y','-i',str(out/'assets'/s['asset']),'-i',str(cover),'-filter_complex',graph,'-map','[v]','-an','-r','25','-frames:v',str(s['frames']),'-c:v','h264_nvenc','-cq','18',str(dst)],check=True)
replacements.append((s['asset'],dst))
exec(open('inspect_smile.py').read().split('report=')[0])
assert t.GetName()=='Anas & Hiba - Cinematic Comedy Cut'
items=t.GetItemListInTrack('video',1)
for old,dst in replacements:
 item=next(x for x in items if Path(x.GetMediaPoolItem().GetClipProperty('File Path')).name==old)
 assert item.GetMediaPoolItem().ReplaceClip(str(dst)),old
assert r.GetProjectManager().SaveProject()
print('Framing fixes saved',flush=True)

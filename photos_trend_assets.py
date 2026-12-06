import subprocess,concurrent.futures,json
from pathlib import Path
out=Path('photos-fashion/trend').resolve()
cuts=[(4858,19,-1),(4875,19,1),(4898,14,-1),(4935,14,1),(4913,10,-1),(4888,11,1),(4845,9,-1),(4944,12,1)]
def card(job):
 n,frames,direction=job
 q='min(max(t/0.12,0),1)';ease=f'(1-pow(1-{q},3))'
 x=f'(W-w)/2+{direction*22}+{direction*1100}*(1-{ease})'
 vf=f"[1:v]scale=900:1600:force_original_aspect_ratio=increase,crop=900:1600,pad=944:1644:22:22:white,format=rgba,rotate={direction*.014}:ow=980:oh=1680:c=none[p];[0:v][p]overlay=x='{x}':y='120+12*(1-{ease})':shortest=1,drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='TOWN TEAM   /   AFTER HOURS':fontsize=23:fontcolor=0x151515:x=(w-tw)/2:y=1848,format=yuv420p[v]"
 subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=0xf5f3ef:s=1080x1920:r=25','-loop','1','-i',fr'D:\editing\reels\DSC_{n}.JPG','-filter_complex',vf,'-map','[v]','-frames:v',str(frames),'-r','25','-c:v','libx264','-preset','fast','-crf','17','-threads','2',str(out/f'Direction-{n}.mp4')],check=True)
def plain(job):
 n,frames,zoom=job
 subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',fr'D:\editing\reels\DSC_{n}.JPG','-vf',f'scale=1280:1920,crop=1080:1920,scale={round(1080*zoom/2)*2}:{round(1920*zoom/2)*2},crop=1080:1920,setsar=1,format=yuv420p','-frames:v',str(frames),'-r','25','-c:v','libx264','-preset','fast','-crf','17','-threads','2',str(out/f'Hero-{n}.mp4')],check=True)
with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(card,cuts))
with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(plain,[(4904,18,1),(4909,16,1.30),(4860,16,1.08),(4939,23,1)]))
(out/'direction-cues.json').write_text(json.dumps([dict(photo=n,frames=f,direction='left' if d<0 else 'right') for n,f,d in cuts],indent=2))
print('Directional photographs and detail shots ready',flush=True)

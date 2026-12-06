import subprocess,concurrent.futures
from pathlib import Path
out=Path('photos-fashion/white-consistent').resolve();out.mkdir(exist_ok=True)
def make(job):
 n,direction=job;q='min(max(t/0.12,0),1)';ease=f'(1-pow(1-{q},3))'
 vf=f"[1:v]scale=900:1600:force_original_aspect_ratio=increase,crop=900:1600,pad=944:1644:22:22:white,format=rgba,rotate={direction*.014}:ow=980:oh=1680:c=none[p];[0:v][p]overlay=x='(W-w)/2+{direction*22}+{direction*1100}*(1-{ease})':y='120+12*(1-{ease})':shortest=1,drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='TOWN TEAM   /   AFTER HOURS':fontsize=23:fontcolor=0x151515:x=(w-tw)/2:y=1848,format=yuv420p[v]"
 subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=0xf5f3ef:s=1080x1920:r=25','-loop','1','-i',fr'D:\editing\reels\DSC_{n}.JPG','-filter_complex',vf,'-map','[v]','-frames:v','10','-r','25','-c:v','libx264','-preset','fast','-crf','17','-threads','2',str(out/f'White-Profile-{n}.mp4')],check=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(make,[(4741,-1),(4747,1)]))
print('Left and right white profile cards ready',flush=True)

import subprocess
from pathlib import Path
out=Path('photos-fashion/repeated-slide').resolve();out.mkdir(exist_ok=True)
cmd=['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=0xf5f3ef:s=1080x1920:r=25:d=1.8','-loop','1','-i',r'D:\editing\reels\DSC_4741.JPG','-loop','1','-i',r'D:\editing\reels\DSC_4747.JPG']
f=["[1:v]scale=820:1458:force_original_aspect_ratio=increase,crop=820:1458,pad=860:1498:20:20:white,format=rgba,rotate=-0.014:ow=900:oh=1540:c=none,split=2[l0][l2]", "[2:v]scale=820:1458:force_original_aspect_ratio=increase,crop=820:1458,pad=860:1498:20:20:white,format=rgba,rotate=0.014:ow=900:oh=1540:c=none,split=2[r1][r3]"]
starts=[0,.4,.84,1.24];last='0:v'
for j,(start,label) in enumerate(zip(starts,['l0','r1','l2','r3'])):
 q=f'min(max((t-{start})/0.20,0),1)';ease=f'(1-pow(1-{q},2))'
 if j<3:
  qout=f'min(max((t-{starts[j+1]})/0.20,0),1)';exit=f'({qout}*{qout})'
 else:exit='0'
 if j%2==0:x=f'-960+1100*{ease}+960*{exit}'
 else:x=f'1140-1100*{ease}-1000*{exit}'
 f.append(f"[{last}][{label}]overlay=x='{x}':y='180+15*(1-{ease})':enable='gte(t,{start})':shortest=1[v{j}]")
 last=f'v{j}'
f.append(f"[{last}]drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='TOWN TEAM   /   AFTER HOURS':fontsize=23:fontcolor=0x151515:x=(w-tw)/2:y=1848,format=yuv420p[v]")
cmd+=['-filter_complex',';'.join(f),'-map','[v]','-frames:v','45','-r','25','-c:v','libx264','-preset','fast','-crf','17','-threads','4',str(out/'Left-Right-Left-Right-Movement.mp4')]
subprocess.run(cmd,check=True)
subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',r'D:\editing\reels\DSC_4738.JPG','-vf','scale=1280:1920,crop=1080:1920,setsar=1,format=yuv420p','-frames:v','13','-r','25','-c:v','libx264','-preset','fast','-crf','17','-threads','2',str(out/'Front-Facing-After-Repeats.mp4')],check=True)
print('Repeated left/right movements and front-facing hold ready',flush=True)

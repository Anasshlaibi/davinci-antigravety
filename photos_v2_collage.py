import subprocess
from pathlib import Path
out=Path('photos-fashion/v2').resolve();out.mkdir(exist_ok=True)
cmd=['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=0xf3f1ed:s=1080x1920:r=25:d=2.4']
for n in [4858,4875,4907,4944]:cmd+=['-loop','1','-i',fr'D:\editing\reels\DSC_{n}.JPG']
cmd+=['-loop','1','-i',r'C:\Users\HELIOS NEO 16\Downloads\logo png 2.png']
filters=[]
filters.append("[0:v]drawtext=fontfile='C\:/Windows/Fonts/arial.ttf':text='AFTER HOURS   /   PHOTO SESSION':fontsize=23:fontcolor=0x181818:x=(w-tw)/2:y=215,drawtext=fontfile='C\:/Windows/Fonts/arial.ttf':text='01     /     02     /     03     /     04':fontsize=22:fontcolor=0x444444:x=(w-tw)/2:y=1840[base]")
last='base'
for j,(x,y,angle) in enumerate([(30,280,-.02),(550,280,.018),(30,1080,.018),(550,1080,-.016)]):
 start=j*.16
 q=f'min(max((t-{start})/0.36,0),1)';ease=f'(1-pow(1-{q},3))'
 # Printed photographs, white margins, slight rotation, and a soft-looking offset shadow.
 filters.append(f'[{j+1}:v]scale=460:690:force_original_aspect_ratio=increase,crop=460:690,pad=500:730:20:20:white,format=rgba,rotate={angle}:ow=520:oh=750:c=none[card{j}]')
 shadow=f'shadow{j}'
 filters.append(f'[{last}]drawbox=x={x+7}:y={y+10}:w=504:h=734:color=black@0.12:t=fill:enable=gte(t\,{start+.30})[{shadow}]')
 if j%2==0:xx=f'{x}-600*(1-{ease})'
 else:xx=f'{x}+600*(1-{ease})'
 filters.append(f'[{shadow}][card{j}]overlay=x=\'{xx}\':y=\'{y}-10+28*(1-{ease})\':enable=\'gte(t,{start})\':shortest=1[p{j}]')
 last=f'p{j}'
filters.append('[5:v]scale=800:-1,format=rgba[logo]')
filters.append(f'[{last}][logo]overlay=x=(W-w)/2:y=-65:shortest=1,format=yuv420p[v]')
cmd+=['-filter_complex',';'.join(filters),'-map','[v]','-frames:v','60','-r','25','-c:v','libx264','-preset','fast','-crf','17','-threads','4',str(out/'White-Editorial-Contact-Sheet.mp4')]
subprocess.run(cmd,check=True);print('White print layout ready',flush=True)

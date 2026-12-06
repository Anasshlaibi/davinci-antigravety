import subprocess,concurrent.futures,json
from pathlib import Path
out=Path('photos-fashion/source-review/update').resolve();out.mkdir(exist_ok=True)
photos=[4738,4858,4825,4898,4721,4935,4754,4875,4834,4913]
starts=[0,10,20,31,42,51,63,71,82,96,110]
jobs=[(n,starts[j+1]-starts[j],-1 if j%2==0 else 1) for j,n in enumerate(photos)]
def card(job):
 n,frames,direction=job;q='min(max(t/0.12,0),1)';ease=f'(1-pow(1-{q},3))'
 x=f'(W-w)/2+{direction*22}+{direction*1100}*(1-{ease})'
 vf=f"[1:v]scale=900:1600:force_original_aspect_ratio=increase,crop=900:1600,pad=944:1644:22:22:white,format=rgba,rotate={direction*.014}:ow=980:oh=1680:c=none[p];[0:v][p]overlay=x='{x}':y='120+12*(1-{ease})':shortest=1,drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='TOWN TEAM   /   AFTER HOURS':fontsize=23:fontcolor=0x151515:x=(w-tw)/2:y=1848,format=yuv420p[v]"
 subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=0xf5f3ef:s=1080x1920:r=25','-loop','1','-i',fr'D:\editing\reels\DSC_{n}.JPG','-filter_complex',vf,'-map','[v]','-frames:v',str(frames),'-r','25','-c:v','libx264','-preset','fast','-crf','17','-threads','2',str(out/f'Select-{n}.mp4')],check=True)
def hero(job):
 n,frames=job
 subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',fr'D:\editing\reels\DSC_{n}.JPG','-vf','scale=1280:1920,crop=1080:1920,setsar=1,format=yuv420p','-frames:v',str(frames),'-r','25','-c:v','libx264','-preset','fast','-crf','17','-threads','2',str(out/f'New-Hero-{n}.mp4')],check=True)
with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(card,jobs))
with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(hero,[(4867,16),(4630,16),(4764,23)]))
(out/'source-select-cues.json').write_text(json.dumps([{'photo':n,'frames':f,'direction':d,'start':starts[j],'arrival':starts[j]+3} for j,(n,f,d) in enumerate(jobs)],indent=2))
collage_source=Path('photos_v2_collage.py').read_text()
collage_source=collage_source.replace("Path('photos-fashion/v2').resolve()",repr(str(out))+";out=Path(out)")
collage_source=collage_source.replace('[4858,4875,4907,4944]','[4738,4858,4825,4913]')
exec(compile(collage_source,'new-source-collage','exec'))
print('Expanded source selections ready',flush=True)

import subprocess,concurrent.futures,json
from pathlib import Path
out=Path('photos-fashion/v2').resolve();out.mkdir(exist_ok=True)
data=json.loads(Path('photos-fashion/edit-plan.json').read_text())
plain={}
for shot in data['shots']:
 if shot['name'].startswith('Pose-'):
  start=shot['start'];n=int(shot['name'][5:9])
  if 90<=start<182 or 240<=start<285 or 345<=start<381 or 405<=start<525:
   plain[n]=max(plain.get(n,0),shot['frames'])
def make(pair):
 n,frames=pair
 subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',fr'D:\editing\reels\DSC_{n}.JPG','-vf','scale=1280:1920,crop=1080:1920,setsar=1,format=yuv420p','-frames:v',str(frames),'-r','25','-c:v','libx264','-preset','fast','-crf','17','-threads','2',str(out/f'Frames-{n}.mp4')],check=True)
with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(make,plain.items()))
(out/'plain-runs.json').write_text(json.dumps(plain,indent=2))
print('Straight photo frames ready',len(plain),flush=True)

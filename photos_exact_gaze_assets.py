import subprocess,concurrent.futures
from pathlib import Path
out=Path('photos-fashion/exact-gaze').resolve();out.mkdir(exist_ok=True)
jobs=[(4741,13),(4732,11),(4739,9),(4738,12),(4755,8),(4822,24),(4865,22),(4944,22),(4941,20),(4864,11)]
def make(job):
 n,frames=job
 subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',fr'D:\editing\reels\DSC_{n}.JPG','-vf','scale=1280:1920,crop=1080:1920,setsar=1,format=yuv420p','-frames:v',str(frames),'-r','25','-c:v','libx264','-preset','fast','-crf','17','-threads','2',str(out/f'Gaze-{n}.mp4')],check=True)
with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(make,jobs))
print('Exact gaze photographs ready',flush=True)

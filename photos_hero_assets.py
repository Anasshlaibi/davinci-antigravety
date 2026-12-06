import subprocess,concurrent.futures
from pathlib import Path
out=Path('photos-fashion').resolve()
jobs=[(4873,12),(4881,24),(4898,28),(4904,30),(4909,15),(4916,6),(4917,6),(4944,24),(4970,12),(4844,10),(4845,10),(4846,10),(4854,5),(4855,5),(4856,5),(4857,5),(4858,10)]
jobs += [(n,4) for n in [4874,4875,4876,4878,4879,4880]]
jobs += [(n,2) for n in range(4882,4898)]
jobs += [(n,3) for n in range(4910,4916)]
jobs += [(n,3) for n in range(4935,4947) if n!=4944]
jobs += [(n,2) for n in range(4947,4970)]
def render(job):
 n,frames=job;path=out/f'Pose-{n}.mp4'
 if path.exists():return
 vf=f"scale=1280:1920,crop=1080:1920,zoompan=z='1+0.025*on/{max(frames-1,1)}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1080x1920:fps=25,format=yuv420p"
 subprocess.run(['ffmpeg','-v','error','-y','-i',fr'D:\editing\reels\DSC_{n}.JPG','-vf',vf,'-frames:v',str(frames),'-c:v','libx264','-preset','fast','-crf','17','-threads','2',str(path)],check=True)
with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(render,jobs))
print('Hero holds ready')

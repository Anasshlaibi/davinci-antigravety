import subprocess,concurrent.futures
from pathlib import Path
out=Path('photos-fashion/final-polish').resolve()
jobs=[(4738,10),(4721,7),(4898,11),(4935,10),(4875,10),(4825,11),(4834,14),(4913,14)]
def make(job):
 n,frames=job
 subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',fr'D:\editing\reels\DSC_{n}.JPG','-vf','scale=1280:1920,crop=1080:1920,setsar=1,format=yuv420p','-frames:v',str(frames),'-r','25','-c:v','libx264','-preset','fast','-crf','17','-threads','2',str(out/f'Full-Photo-{n}.mp4')],check=True)
with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(make,jobs))
exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='photos' and t.GetName()=='Town Team - Your Previous Edit - Working Copy'
assert not p.IsRenderingInProgress()
mp=p.GetMediaPool();changed=0
for item in t.GetItemListInTrack('video',1):
 if not item.GetName().startswith('Select-'):continue
 n=int(item.GetName()[7:11]);media=mp.ImportMedia([str(out/f'Full-Photo-{n}.mp4')])[0]
 before=item.GetStart(),item.GetEnd()
 assert item.AddTake(media,0,item.GetDuration());assert item.SelectTakeByIndex(item.GetTakesCount());assert item.FinalizeTake()
 assert (item.GetStart(),item.GetEnd())==before
 item.SetProperty('Scaling',3);changed+=1
assert changed==8,changed
assert r.GetProjectManager().SaveProject()
print('White treatment limited to the opening left/right pair and contact sheet',flush=True)

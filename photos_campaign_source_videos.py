from pathlib import Path
import subprocess,json,concurrent.futures
from PIL import Image,ImageDraw
out=Path('photos-fashion/source-review').resolve()
nums=[4801,4802,4803,4804,4805,4806,4843,4847,4848,4849,4871,4872,4877]
def inspect(n):
 path=Path(fr'D:\editing\reels\PAT_{n}.MOV')
 meta=json.loads(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','json',str(path)],capture_output=True,text=True,check=True).stdout)
 duration=float(meta['format']['duration']);target=out/f'video-{n}.jpg'
 subprocess.run(['ffmpeg','-v','error','-y','-ss',str(duration*.5),'-i',str(path),'-frames:v','1','-vf','transpose=cclock,scale=180:320',str(target)],check=True)
 return n,duration,target
with concurrent.futures.ThreadPoolExecutor(4) as pool:res=list(pool.map(inspect,nums))
sheet=Image.new('RGB',(900,1050),'#181818');draw=ImageDraw.Draw(sheet)
for j,(n,duration,path) in enumerate(res):
 x=j%5*180;y=j//5*350;sheet.paste(Image.open(path),(x,y));draw.text((x+3,y+322),f'PAT_{n} / {duration:.1f}s',fill='white')
sheet.save(out/'campaign-videos.jpg')
print('Campaign video takes inspected',len(res),flush=True)

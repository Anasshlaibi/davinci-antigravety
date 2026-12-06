import json,subprocess,concurrent.futures
from pathlib import Path
from PIL import Image,ImageDraw
out=Path('lwi-revision');out.mkdir(exist_ok=True)
data=json.loads(Path('smile-inspect.json').read_text())
items=data['tracks'][0]['items'][1:-1]
def thumb(pair):
 idx,i=pair
 path=out/f'thumb-{idx}.jpg'
 subprocess.run(['ffmpeg','-v','error','-y','-ss',str((i['offset']+i['duration']/2)/50),'-i',i['path'],'-frames:v','1','-vf','scale=320:180',str(path)],capture_output=True)
 return idx,i,path
results=list(concurrent.futures.ThreadPoolExecutor(6).map(thumb,enumerate(items)))
for page in range(3):
 sheet=Image.new('RGB',(1600,1440),'#111827');draw=ImageDraw.Draw(sheet)
 for k,(idx,i,path) in enumerate(results[page*35:(page+1)*35]):
  x=(k%5)*320;y=(k//5)*205
  if path.exists():sheet.paste(Image.open(path),(x,y))
  draw.text((x+5,y+181),f'{idx}: {i["name"]}',fill='white')
 sheet.save(out/f'overview-{page}.jpg')

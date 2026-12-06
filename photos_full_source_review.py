from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
import json,concurrent.futures
out=Path('photos-fashion/source-review').resolve();out.mkdir(exist_ok=True)
files=sorted(Path('D:/editing/reels').glob('*.JPG'))
def thumb(path):
 im=Image.open(path);im.draft('RGB',(180,160));im=ImageOps.exif_transpose(im);im.thumbnail((174,150))
 return path,im.copy()
results=list(concurrent.futures.ThreadPoolExecutor(6).map(thumb,files))
per=104
for page in range((len(results)+per-1)//per):
 sheet=Image.new('RGB',(1440,2236),'#181818');draw=ImageDraw.Draw(sheet)
 for j,(path,im) in enumerate(results[page*per:(page+1)*per]):
  x=j%8*180;y=j//8*172;sheet.paste(im,(x+(180-im.width)//2,y));draw.text((x+5,y+151),path.name,fill='white')
 sheet.save(out/f'all-photos-{page}.jpg')
(out/'all-source-photos.json').write_text(json.dumps([str(p) for p in files],indent=2))
print('Reviewed source inventory',len(files),'photos',flush=True)

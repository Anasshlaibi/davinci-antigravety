import json,subprocess,concurrent.futures
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
out=Path('photos-fashion');data=json.loads((out/'source-inspect.json').read_text())
photos=sorted([x for x in data['clips'] if x['path'].lower().endswith(('.jpg','.jpeg'))],key=lambda x:x['name'])
for page in range((len(photos)+35)//36):
 sheet=Image.new('RGB',(1440,1320),'#151515');draw=ImageDraw.Draw(sheet)
 for j,i in enumerate(photos[page*36:(page+1)*36]):
  im=ImageOps.exif_transpose(Image.open(i['path']));im.thumbnail((235,195))
  x=j%6*240;y=j//6*220;sheet.paste(im,(x+(240-im.width)//2,y))
  draw.text((x+10,y+200),i['name'],fill='white')
 sheet.save(out/f'photos-{page}.jpg')
first=data['items'][0]
def frame(pair):
 idx,sec=pair
 subprocess.run(['ffmpeg','-v','error','-y','-ss',str(sec),'-i',first['path'],'-frames:v','1','-vf','transpose=clock,scale=270:480',str(out/f'entrance-{idx}.jpg')],capture_output=True)
list(concurrent.futures.ThreadPoolExecutor(4).map(frame,enumerate([1,3,5,7,9,11])))
sheet=Image.new('RGB',(1620,500))
for j in range(6):sheet.paste(Image.open(out/f'entrance-{j}.jpg'),(j*270,0))
sheet.save(out/'entrance-overview.jpg')
print('photos',len(photos));print(photos[0]['path']);print(photos[0]['properties']['Resolution'])

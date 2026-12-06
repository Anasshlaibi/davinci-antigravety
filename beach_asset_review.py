from pathlib import Path
import json,subprocess,io
from PIL import Image,ImageDraw
out=Path('beach-vlog');p=json.load(open(out/'edit-plan.json'))
for group in range(2):
 sheet=Image.new('RGB',(5*160,5*310));d=ImageDraw.Draw(sheet)
 for j,s in enumerate(p['shots'][group*25:(group+1)*25]):
  b=subprocess.check_output(['ffmpeg','-v','error','-ss',str(min(.8,s['duration']/2)),'-i',str(out/'assets'/s['asset']),'-frames:v','1','-vf','scale=160:284','-f','image2pipe','-vcodec','mjpeg','-'])
  x=j%5*160;y=j//5*310;sheet.paste(Image.open(io.BytesIO(b)),(x,y));d.text((x,y+286),f"{s['index']:02d} {s['clip']} {s['kind']}",fill='white')
 sheet.save(out/f'assembly-check-{group+1}.jpg')

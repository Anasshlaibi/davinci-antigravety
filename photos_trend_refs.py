from pathlib import Path
import subprocess,json
from PIL import Image,ImageDraw
out=Path('photos-fashion/trend').resolve();out.mkdir(exist_ok=True)
refs={'left-right':Path(r'C:\Users\HELIOS NEO 16\Downloads\To the left to the right.mp4'),'wayne':Path(r'C:\Users\HELIOS NEO 16\Downloads\BTS OF HOW WE SHOT OUR VIRAL “WAYNE” CAMPAIGN!.mp4')}
for name,path in refs.items():
 folder=out/name;folder.mkdir(exist_ok=True)
 subprocess.run(['ffmpeg','-v','error','-y','-i',str(path),'-vf','fps=2,scale=320:-1',str(folder/'frame-%03d.jpg')],check=True)
 files=sorted(folder.glob('frame-*.jpg'));w,h=(320,180) if name=='left-right' else (180,320)
 per=30
 for page in range((len(files)+per-1)//per):
  sheet=Image.new('RGB',(w*6,(h+24)*5),'#151515');draw=ImageDraw.Draw(sheet)
  for j,f in enumerate(files[page*per:(page+1)*per]):
   im=Image.open(f);im.thumbnail((w,h));x=j%6*w;y=j//6*(h+24);sheet.paste(im,(x,y));draw.text((x+5,y+h+3),f'{(page*per+j)*.5:.1f}s',fill='white')
  sheet.save(out/f'{name}-review-{page}.jpg')
 subprocess.run(['ffmpeg','-v','error','-y','-i',str(path),'-vn','-ac','1','-ar','16000',str(out/(name+'.wav'))],check=True)
print('Reference frames and audio ready',flush=True)

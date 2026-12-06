from pathlib import Path
import subprocess,json,concurrent.futures,io
from PIL import Image,ImageOps,ImageDraw
root=Path(r'C:\Users\HELIOS NEO 16\Videos\New folder');out=Path('beach-vlog').resolve();(out/'review').mkdir(exist_ok=True)
files=sorted(root.glob('*.MP4'));records=[]
def review(path):
 meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,width,height,r_frame_rate:format=duration','-of','json',str(path)]))
 dur=float(meta['format']['duration']);v=next(s for s in meta['streams'] if s['codec_type']=='video')
 row=Image.new('RGB',(800,170));d=ImageDraw.Draw(row);times=[dur*q for q in [.12,.37,.62,.86]]
 for j,t in enumerate(times):
  b=subprocess.check_output(['ffmpeg','-v','error','-threads','1','-ss',str(t),'-i',str(path),'-map','0:v:0','-frames:v','1','-vf','scale=192:140:force_original_aspect_ratio=decrease','-f','image2pipe','-vcodec','mjpeg','-threads','1','-'])
  im=Image.open(io.BytesIO(b));row.paste(im,(j*200,0));d.text((j*200,143),f'{path.stem[-6:]}  {t:.1f}s',fill='white')
 row.save(out/'review'/(path.stem+'.jpg'))
 record=dict(name=path.name,path=str(path),duration=dur,width=v['width'],height=v['height'],fps=v['r_frame_rate'],times=times)
 print(path.name,round(dur,1),flush=True);return record
with concurrent.futures.ThreadPoolExecutor(3) as pool:records=list(pool.map(review,files))
(out/'inventory.json').write_text(json.dumps(records,indent=2))
for group in range((len(records)+7)//8):
 sheet=Image.new('RGB',(800,8*170))
 for j,rec in enumerate(records[group*8:(group+1)*8]):sheet.paste(Image.open(out/'review'/(Path(rec['name']).stem+'.jpg')),(0,j*170))
 sheet.save(out/f'clips-{group+1}.jpg')
photos=sorted(root.glob('*.JPG'));sheet=Image.new('RGB',(6*200,3*230));d=ImageDraw.Draw(sheet)
for j,path in enumerate(photos):
 im=ImageOps.contain(ImageOps.exif_transpose(Image.open(path)),(194,200));x=j%6*200;y=j//6*230;sheet.paste(im,(x,y));d.text((x,y+202),path.stem[-10:],fill='white')
sheet.save(out/'photos.jpg')
print('Review ready',len(records),len(photos),flush=True)

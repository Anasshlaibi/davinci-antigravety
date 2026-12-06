import json, subprocess, wave
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw
exec(open('inspect_smile.py').read().split('report=')[0])
assert p.GetName()=='Untitled Project 151'
out=Path('iris-review').resolve();out.mkdir(exist_ok=True)
fps=float(t.GetSetting('timelineFrameRate'));start=t.GetStartFrame()
entries=[];pcm=bytearray()
for n,i in enumerate(t.GetItemListInTrack('audio',1)):
 m=i.GetMediaPoolItem();path=m.GetClipProperty('File Path')
 e=dict(index=n,path=path,start=(i.GetStart()-start)/fps,end=(i.GetEnd()-start)/fps,source_start=i.GetLeftOffset()/fps)
 entries.append(e)
 wav=out/f'segment-{n:02}.wav'
 subprocess.run(['ffmpeg','-v','error','-y','-ss',str(e['source_start']),'-i',path,'-t',str(e['end']-e['start']),'-vn','-ar','16000','-ac','1','-c:a','pcm_s16le',str(wav)],check=True)
 with wave.open(str(wav),'rb') as w: pcm.extend(w.readframes(w.getnframes()))
 jpg=out/f'frame-{n:02}.jpg'
 subprocess.run(['ffmpeg','-v','error','-y','-ss',str(e['source_start']+.4),'-i',path,'-frames:v','1','-vf','scale=640:-2',str(jpg)],check=True)
with wave.open(str(out/'timeline-dialogue.wav'),'wb') as w:
 w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(pcm)
(out/'timeline.json').write_text(json.dumps(dict(project=p.GetName(),timeline=t.GetName(),fps=fps,segments=entries),indent=2),encoding='utf-8')
sheet=Image.new('RGB',(960,630),'#181818');draw=ImageDraw.Draw(sheet)
for n,e in enumerate(entries):
 im=Image.open(out/f'frame-{n:02}.jpg');im.thumbnail((320,180))
 x=n%3*320;y=n//3*210;sheet.paste(im,(x,y))
 draw.text((x+5,y+182),f"{e['start']:.2f}-{e['end']:.2f}s | {Path(e['path']).name}",fill='white')
sheet.save(out/'timeline-contact.jpg')
print(json.dumps(entries,indent=2))

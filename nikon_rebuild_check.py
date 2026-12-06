exec(open('inspect_smile.py').read().split('report=')[0])
from PIL import Image,ImageDraw
import time
out=Path('nikon-commercial').resolve()
assert p.GetName()=='Untitled Project 148'
assert t.GetName()=='PAT_6149 - Creamy Daylight Grade'
it=t.GetItemListInTrack('video',1)[0]
assert it.GetName()=='PAT_6149.NEV'
presets=json.loads((out/'rebuild-presets.json').read_text())
canvas=Image.new('RGB',(960*2,540*((len(presets)+2)//2)))
t.SetCurrentTimecode('01:00:10:12')
for i,name in enumerate(presets):
 assert it.GetNodeGraph().ApplyGradeFromDRX(str(out/f'{name}.drx'),0)
 time.sleep(.3)
 assert p.ExportCurrentFrameAsStill(str(out/f'{name}.png'))
 im=Image.open(out/f'{name}.png');im.thumbnail((960,540));ImageDraw.Draw(im).text((15,15),name,fill='white',stroke_width=2,stroke_fill='black');canvas.paste(im,((i%2)*960,(i//2)*540))
im=Image.open(out/'isolation-0.png');im.thumbnail((960,540));ImageDraw.Draw(im).text((15,15),'RAW technical baseline',fill='white',stroke_width=2,stroke_fill='black');i=len(presets);canvas.paste(im,((i%2)*960,(i//2)*540))
canvas.save(out/'rebuild-comparison.jpg',quality=92)
print('Variants captured')

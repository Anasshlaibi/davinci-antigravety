exec(open('inspect_smile.py').read().split('report=')[0])
from PIL import Image,ImageDraw
import time
out=Path('nikon-commercial').resolve()
assert p.GetName()=='Untitled Project 148' and t.GetName()=='PAT_6149 - Creamy Daylight Grade'
it=t.GetItemListInTrack('video',1)[0]
assert it.GetName()=='PAT_6149.NEV'
assert t.GetSetting('colorScienceMode')=='davinciYRGBColorManagedv2'
assert t.GetSetting('colorSpaceTimeline')=='DaVinci WG/Intermediate'
assert t.GetSetting('colorSpaceOutput')=='Rec.709 Gamma 2.4'
assert it.GetNodeGraph().ApplyGradeFromDRX(str(out/'Creamy-Daylight.drx'),0)
for seconds in [10,35,75,120,145]:
 assert t.SetCurrentTimecode(f'01:{seconds//60:02d}:{seconds%60:02d}:12')
 time.sleep(.35)
 assert p.ExportCurrentFrameAsStill(str(out/f'graded-{seconds}s.png'))
 im=Image.open(out/f'graded-{seconds}s.png');im.thumbnail((1280,720));im.save(out/f'preview-{seconds}s.jpg')
assert t.SetCurrentTimecode('01:00:10:12')
assert r.GetProjectManager().SaveProject()
(out/'final-timeline-settings.json').write_text(json.dumps(t.GetSetting(),indent=2))
print('Native RAW grade saved; five 6K quality-control stills exported.')

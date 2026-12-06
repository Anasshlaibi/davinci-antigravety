import subprocess,json
from pathlib import Path
out=Path('iris-review/power').resolve();entries=json.loads(Path('iris-review/timeline.json').read_text())['segments'];raw=bytearray()
for e in entries:
 raw.extend(subprocess.check_output(['ffmpeg','-v','error','-ss',str(e['source_start']),'-i',e['path'],'-t',str(e['end']-e['start']),'-vn','-ar','48000','-ac','2','-f','f32le','pipe:1']))
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar','48000','-ac','2','-i','pipe:0','-af','loudnorm=I=-18:TP=-3:LRA=9','-ar','48000','-c:a','pcm_s24le',str(out/'Iris-Dialogue-Headroom.wav')],input=raw,check=True)
exec(open('inspect_smile.py').read().split('report=')[0])
assert t.GetName()=='Iris - Black Friday - Power Talking Head'
items=t.GetItemListInTrack('audio',1);assert t.DeleteClips(items,False)
m=p.GetMediaPool().ImportMedia([str(out/'Iris-Dialogue-Headroom.wav')])[0]
assert p.GetMediaPool().AppendToTimeline([dict(mediaPoolItem=m,startFrame=0,endFrame=1411,recordFrame=t.GetStartFrame(),mediaType=2,trackIndex=1)])
t.SetTrackName('audio',1,'DIALOGUE / full-resolution balanced voice');assert r.GetProjectManager().SaveProject()

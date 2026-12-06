from pathlib import Path
import subprocess,json,whisper,torch
torch.set_num_threads(4)
out=Path('beach-vlog').resolve();files={p.stem.split('_')[-2]:p for p in Path(r'C:\Users\HELIOS NEO 16\Videos\New folder').glob('*.MP4')}
jobs=[('0233',0,42),('0234',0,32),('0243',42,28),('0256',170,30),('0264',49,33),('0265',0,30),('0267',0,21),('0274',0,25),('0275',0,40),('0289',15,17),('0290',0,18),('0297',0,35),('0298',400,35)]
model=whisper.load_model('base');results=[]
for num,start,dur in jobs:
 path=out/f'speech-{num}.wav'
 subprocess.run(['ffmpeg','-v','error','-y','-ss',str(start),'-i',str(files[num]),'-t',str(dur),'-vn','-ar','16000','-ac','1',str(path)],check=True)
 result=model.transcribe(str(path),language='ar',fp16=False,condition_on_previous_text=False,verbose=False)
 entry=dict(clip=num,offset=start,text=result['text'],segments=[dict(start=s['start']+start,end=s['end']+start,text=s['text'],no_speech_prob=s['no_speech_prob']) for s in result['segments']]);results.append(entry)
 (out/'dialogue-review.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(entry,ensure_ascii=True),flush=True)

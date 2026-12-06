from pathlib import Path
import subprocess,json,whisper,torch
torch.set_num_threads(4)
out=Path('beach-vlog').resolve();files={p.stem.split('_')[-2]:p for p in Path(r'C:\Users\HELIOS NEO 16\Videos\New folder').glob('*.MP4')}
jobs=[('0233',0,14),('0256',182,12),('0264',50,12),('0274',0,17),('0275',35,16),('0289',18,10),('0290',5,12),('0297',58,16),('0298',407,15)]
model=whisper.load_model('small');results=[]
for num,start,dur in jobs:
 path=out/f'checked-{num}.wav'
 result=subprocess.run(['ffmpeg','-v','error','-y','-ss',str(start),'-i',str(files[num]),'-t',str(dur),'-vn','-af','highpass=f=150,lowpass=f=6000,afftdn=nf=-22','-ar','16000','-ac','1',str(path)],capture_output=True)
 if result.returncode:continue
 result=model.transcribe(str(path),language='ar',fp16=False,condition_on_previous_text=False,verbose=False)
 entry=dict(clip=num,offset=start,text=result['text'],segments=[dict(start=s['start']+start,end=s['end']+start,text=s['text']) for s in result['segments']]);results.append(entry)
 (out/'checked-dialogue.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(entry,ensure_ascii=True),flush=True)

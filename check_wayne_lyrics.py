from pathlib import Path
import whisper,torch,json
torch.set_num_threads(4)
src=next(Path(r'C:\Users\HELIOS NEO 16\Downloads').glob('BTS OF HOW WE SHOT*mp3'))
model=whisper.load_model('base')
result=model.transcribe(str(src),language='en',fp16=False,verbose=False,condition_on_previous_text=False)
Path('photos-fashion/wayne-mp3-lyrics-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
for seg in result['segments']:print(round(seg['start'],2),round(seg['end'],2),seg['text'],flush=True)

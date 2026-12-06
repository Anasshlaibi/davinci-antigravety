import whisper,torch,json
from pathlib import Path
torch.set_num_threads(4)
out=Path('photos-fashion/trend').resolve()
model=whisper.load_model('base')
for name in ['left-right','wayne']:
 result=model.transcribe(str(out/(name+'.wav')),language='en',fp16=False,word_timestamps=True,verbose=False)
 (out/(name+'-words.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 print(name,result['text'],flush=True)
 for seg in result['segments']:
  print(seg['start'],seg['end'],seg['text'],flush=True)

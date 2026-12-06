import whisper,torch,json
from pathlib import Path
torch.set_num_threads(6);out=Path('iris-review');m=whisper.load_model('turbo')
a=whisper.load_audio(str(out/'supplied-edit-dialogue.wav'));results=[]
for n,(st,en) in enumerate([(0,10),(10,16.28),(16.28,20.8),(20.8,24.8),(24.8,28.22)]):
 for lang in ['fr','ar']:
  r=m.transcribe(a[int(st*16000):int(en*16000)],language=lang,fp16=False,condition_on_previous_text=False,verbose=False,beam_size=5,temperature=(0,.2,.4),word_timestamps=True)
  item=dict(start=st,end=en,language=lang,text=r['text'],segments=r['segments']);results.append(item)
  (out/'transcript-chunks.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
  print(json.dumps({k:item[k] for k in ['start','end','language','text']},ensure_ascii=True),flush=True)

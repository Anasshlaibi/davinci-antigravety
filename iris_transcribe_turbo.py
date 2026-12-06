import whisper,torch,json
from pathlib import Path
torch.set_num_threads(6)
out=Path('iris-review').resolve()
print('Loading large-v3-turbo',flush=True)
model=whisper.load_model('turbo')
result=model.transcribe(str(out/'supplied-edit-dialogue.wav'),language='ar',fp16=False,word_timestamps=True,condition_on_previous_text=False,verbose=False,temperature=0,initial_prompt='الدارجة المغربية مع الفرنسية. Black Friday.')
(out/'transcript-turbo-ar.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
for s in result['segments']:
 print(json.dumps({k:s[k] for k in ['start','end','text','avg_logprob','no_speech_prob']},ensure_ascii=True),flush=True)

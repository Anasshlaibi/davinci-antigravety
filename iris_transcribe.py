import whisper,torch,json
from pathlib import Path
torch.set_num_threads(6)
out=Path('iris-review').resolve()
model=whisper.load_model('small')
result=model.transcribe(str(out/'timeline-dialogue.wav'),language='ar',fp16=False,word_timestamps=True,condition_on_previous_text=False,verbose=False)
(out/'transcript-small-ar.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
for s in result['segments']:
 print(json.dumps({k:s[k] for k in ['start','end','text','avg_logprob','no_speech_prob']},ensure_ascii=True),flush=True)

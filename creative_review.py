import json,subprocess,concurrent.futures
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).parent/'edit-analysis'; O=R/'creative'; O.mkdir(exist_ok=True)
old=json.loads((R/'cut_plan.json').read_text()); snap=json.loads((R/'snapshot.json').read_text()); beats=json.loads((R/'beats.json').read_text())
drop={26,36,41,49,54,68,74,81,86,92,102,113}
shots=[dict(x) for x in old['shots'] if x['index'] not in drop]
# Different visual functions receive different breathing room; not a repeating duration pattern.
targets=[]
for x in shots:
    reason=x['reason'].lower(); target=2.5
    if any(w in reason for w in ['wide','context','establish']): target=3.6
    if any(w in reason for w in ['detail','insert','notes']): target=1.05
    if any(w in reason for w in ['reaction','listener','attentive']): target=1.5
    if any(w in reason for w in ['smiling','warm','shared']): target=3.8
    if x['index']==107: target=6.6
    targets.append(target)
start=2346; finish=8197
nodes=[start]+sorted(set(round(t*50) for t in beats['beats'] if start<t*50<finish))+[finish]
# Permit a deliberate closing cut inside the beatless musical tail.
nodes=sorted(set(nodes+[finish-325]))
scale=((finish-start)/50)/sum(targets); targets=[t*scale for t in targets]
dp={0:(0,[])}
for k,target in enumerate(targets):
    nxt={}
    for j,(cost,path) in dp.items():
        for z in range(j+1,len(nodes)):
            dur=(nodes[z]-nodes[j])/50
            if dur>(7 if k==len(shots)-1 else 5.5): break
            if dur<.85 or ((z==len(nodes)-1)!=(k==len(shots)-1)): continue
            value=cost+(dur-target)**2
            if z not in nxt or value<nxt[z][0]: nxt[z]=(value,path+[nodes[z]])
    dp=nxt
ends=dp[len(nodes)-1][1]; at=start
for x,end in zip(shots,ends): x.update(record_start=180000+at,record_end=180000+end,duration=end-at); at=end
def review(x):
    row=next(r for r in snap['rows'] if r['kind']=='video' and r['index']==x['index'])
    center=(x['source_start']+x['source_end']+1)/100; total=(row['left']+row['duration'])/50
    lo=max(row['left']/50,center-5); hi=min(total,center+5); dur=x['duration']/50
    raw=subprocess.run(['ffmpeg','-v','error','-threads','1','-ss',str(lo),'-i',row['path'],'-t',str(hi-lo),'-vf','fps=8,scale=256:144','-pix_fmt','rgb24','-threads','1','-f','rawvideo','-'],capture_output=True,check=True).stdout
    frames=np.frombuffer(raw,np.uint8).reshape(-1,144,256,3); gray=frames.mean(axis=3)
    # Difference is only a shake/activity warning, never an aesthetic quality score.
    energy=np.mean(np.abs(np.diff(gray,axis=0)),axis=(1,2)); length=min(len(frames)-1,round(dur*8))
    candidates=[]
    for a in range(max(1,len(frames)-length)):
        e=energy[a:a+length]; mid=lo+(a+length/2)/8
        score=float(np.percentile(e,90)+.4*np.mean(e)+.6*abs(mid-center))
        candidates.append((score,a))
    _,a=min(candidates); source=round((lo+a/8)*50)
    source=min(source,round(total*50)-x['duration']); source=max(int(row['left']),source)
    x.update(source_start=source,source_end=source+x['duration']-1,scan_start=lo,scan_end=hi,motion_warning_score=float(np.percentile(energy,90)),path=row['path'])
    selected=[]
    for f in np.linspace(0,1,6):
        ix=min(len(frames)-1,max(0,round(((source/50-lo)+(dur-.02)*f)*8)))
        selected.append(Image.fromarray(frames[ix]))
    strip=Image.new('RGB',(1536,170),(20,20,20)); draw=ImageDraw.Draw(strip)
    draw.text((5,3),f"{x['index']} {x['name']} source {source/50:.2f}-{(source+x['duration'])/50:.2f} | {dur:.2f}s | {x['reason']}",fill='white')
    for j,im in enumerate(selected): strip.paste(im,(j*256,25))
    strip.save(O/f"strip_{x['index']}.jpg")
    return x
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    result=[]
    for x in pool.map(review,shots): result.append(x); print(x['name'],x['duration']/50,flush=True)
for page in range((len(result)+5)//6):
    group=result[page*6:(page+1)*6]; sheet=Image.new('RGB',(1536,len(group)*170))
    for j,x in enumerate(group): sheet.paste(Image.open(O/f"strip_{x['index']}.jpg"),(0,j*170))
    sheet.save(O/f'review_{page}.jpg')
old.update(shots=result,selected_shots=len(result),evidence='8 fps motion-window scan and six-frame strips per revised shot; source-safe memory decoding, no full audiovisual playback.')
(O/'plan.json').write_text(json.dumps(old,indent=2),encoding='utf-8')
print('READY',len(result),flush=True)

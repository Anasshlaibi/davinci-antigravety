import json, math
from pathlib import Path
R=Path(__file__).parent/'edit-analysis'
s=json.loads((R/'snapshot.json').read_text()); b=json.loads((R/'beats.json').read_text())
# Index, reviewed source-time centre, editorial reason. Based on contact-sheet review.
choices=[
(23,18.43,'Seated participant exchange'),(24,35.66,'Meeting wide with regional identity'),(25,11.48,'Two participants discussing'),(26,3.71,'Listener reaction'),
(28,8.39,'Establish presentation and table'),(29,4.97,'Presenter gesture'),(30,13.46,'Closer presenter coverage'),(33,2.18,'Attentive listener'),
(34,7.22,'Presentation screen and pointing'),(36,3.05,'Reverse angle listeners'),(38,4.70,'Laptop detail'),(40,3.50,'Seated speaker gesture'),
(41,4.70,'Listening reaction'),(44,16.78,'New presenter wide'),(45,5.27,'Presenter medium'),(46,13.10,'Room and presentation context'),
(47,4.52,'Audience close reaction'),(48,3.86,'Note-taking detail'),(49,4.28,'Note-taker contextual medium'),(50,4.94,'Presenter gesture'),
(53,1.48,'Presenter and audience reverse angle; avoid downward pan'),(54,2.66,'Attentive delegates'),(57,3.86,'Participant discussion'),(60,1.37,'Seated presenter close'),
(64,3.89,'Smiling reaction'),(65,3.05,'Handwritten notes insert'),(66,4.19,'Expressive discussion'),(68,3.77,'Participant and listener two-shot'),
(70,2.60,'Full meeting wide'),(73,3.48,'Participant gesture'),(74,3.77,'Attentive listener'),(76,32.66,'New speaker medium'),
(77,12.80,'Wide table conversation'),(78,8.81,'Speaker hand gesture'),(80,8.51,'Move into standing conversation'),(81,4.88,'Standing reaction'),
(84,3.07,'Reception conversation wide'),(85,2.90,'Two-shot with flags'),(86,5.24,'Listening reaction at reception'),(87,3.29,'Small group conversation'),
(89,9.44,'Browsing publications'),(92,3.17,'Reception group medium'),(94,22.21,'Warm smiling exchange'),(95,2.28,'Smiling reaction close'),
(97,13.62,'Publication detail'),(99,7.55,'Conversational gesture'),(102,4.52,'Standing two-shot'),(104,7.07,'Reverse conversational close'),
(105,5.09,'Participant gesture'),(106,3.59,'Group with publication'),(108,12.50,'Shared publication discussion'),(110,7.88,'Warm exchange'),
(112,7.38,'Smiling final conversation'),(113,2.35,'Wider informal exchange'),(114,6.66,'Expressive closing reaction'),(115,4.10,'Final small-group exchange'),
(107,24.13,'Group portrait closing hold')]
start=2346; finish=8197; n=len(choices); fps=50
beats=sorted(set(round(x*fps) for x in b['beats'] if start<x*fps<finish))
nodes=[start]+beats+[finish]
pattern=b['durations'][1:]; targets=[pattern[i%len(pattern)] for i in range(n)]; targets[-1]=9.55
scale=((finish-start)/fps)/sum(targets); targets=[x*scale for x in targets]
# Dynamic programming: rhythmic variety, measured beat boundaries, longer final portrait.
dp={0:(0,[])}
for k in range(n):
    nxt={}
    for j,(cost,path) in dp.items():
        for z in range(j+1,len(nodes)):
            dur=(nodes[z]-nodes[j])/fps
            if dur> (12 if k==n-1 else 3.5): break
            if dur<1.12: continue
            if (z==len(nodes)-1)!=(k==n-1): continue
            remaining=(finish-nodes[z])/fps
            if remaining < (n-k-1)*1.12 or remaining > (n-k-1)*3.5+12: continue
            value=cost+(dur-targets[k])**2
            if z not in nxt or value<nxt[z][0]: nxt[z]=(value,path+[nodes[z]])
    dp=nxt
assert len(nodes)-1 in dp,'No beat-fitting solution'
ends=dp[len(nodes)-1][1]; plan=[]; at=start
for (index,center,reason),end in zip(choices,ends):
    row=next(x for x in s['rows'] if x['kind']=='video' and x['index']==index)
    assert float(row['fps'])==fps
    duration=end-at
    source=max(int(row['left']),round(center*fps-duration/2))
    source=min(source,int(row['left']+row['duration']-duration))
    assert source>=row['left'] and source+duration<=row['left']+row['duration']
    plan.append(dict(index=index,name=row['name'],media=row['media'],source_start=source,source_end=source+duration-1,record_start=180000+at,record_end=180000+end,duration=duration,reason=reason))
    at=end
result=dict(original_timeline_id=s['id'],protected_end=182346,music_end=188197,selected_shots=len(plan),tempo_estimate=b['tempo'],evidence='3 sampled frames per video placement; waveform beat tracking; exact timeline trim inventory. No trained model or exhaustive playback.',shots=plan)
(R/'cut_plan.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
lines=['# Music continuation plan','','Preserve 22 opening shots and original dissolve through 00:46.92. Keep the existing song placement and settings. Work in a duplicate timeline.','',f'{len(plan)} selected shots; total duration 02:43.94. Source selection based on three sampled frames per placement, not exhaustive playback.','', '|Clip|Timeline seconds|Source seconds|Reason|','|---|---|---|---|']
for x in plan: lines.append(f"|{x['name']}|{(x['record_start']-180000)/50:.2f}–{(x['record_end']-180000)/50:.2f}|{x['source_start']/50:.2f}–{(x['source_end']+1)/50:.2f}|{x['reason']}|")
(R/'cut_plan.md').write_text('\n'.join(lines),encoding='utf-8')
print(json.dumps(dict(shots=len(plan),duration_seconds=finish/50,new_duration_range=[min(x['duration']/50 for x in plan),max(x['duration']/50 for x in plan)],first=plan[0],last=plan[-1]),indent=2))

import os,sys,json
from pathlib import Path
R=Path(__file__).parent/'edit-analysis'; O=R/'creative'
os.environ['RESOLVE_SCRIPT_LIB']=r'C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll'
sys.path.insert(0,r'C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules')
import DaVinciResolveScript as d
r=d.scriptapp('Resolve'); pm=r.GetProjectManager(); p=pm.GetCurrentProject(); mp=p.GetMediaPool()
def fp(t):
    return [dict(kind=k,track=tr,name=i.GetName(),start=i.GetStart(),end=i.GetEnd(),left=i.GetLeftOffset(),right=i.GetRightOffset(),props=i.GetProperty(),color=i.GetClipColor(),enabled=i.GetClipEnabled(),comps=i.GetFusionCompCount()) for k in ['video','audio','subtitle'] for tr in range(1,t.GetTrackCount(k)+1) for i in (t.GetItemListInTrack(k,tr) or [])]
baseline=next(p.GetTimelineByIndex(j) for j in range(1,p.GetTimelineCount()+1) if p.GetTimelineByIndex(j).GetUniqueId()=='4a096921-b911-4d26-9646-ca2456509b7c')
original=next(p.GetTimelineByIndex(j) for j in range(1,p.GetTimelineCount()+1) if p.GetTimelineByIndex(j).GetUniqueId()=='de2b0be9-5415-44a1-b402-036136e45b66')
if sys.argv[1]=='probe':
    t=baseline.DuplicateTimeline('Timeline 1 - Creative refinement'); assert t; assert p.SetCurrentTimeline(t)
    i=next(i for i in t.GetItemListInTrack('video',1) if i.GetStart()>=182346)
    c=i.AddFusionComp(); assert c
    print(json.dumps(dict(timeline=t.GetUniqueId(),item=i.GetName(),attrs=c.GetAttrs(),tools={k:v.GetAttrs() for k,v in c.GetToolList().items()}),default=str),flush=True)
    assert i.DeleteFusionCompByName(c.GetAttrs()['COMPS_Name'])
    pm.SaveProject()
    sys.exit()
plan=json.loads((O/'plan.json').read_text()); before=fp(baseline); orig=fp(original)
t=next(p.GetTimelineByIndex(j) for j in range(1,p.GetTimelineCount()+1) if p.GetTimelineByIndex(j).GetName()=='Timeline 1 - Creative refinement')
assert p.SetCurrentTimeline(t)
media={i.GetMediaPoolItem().GetUniqueId():i.GetMediaPoolItem() for i in baseline.GetItemListInTrack('video',1) if i.GetMediaPoolItem()}
if sys.argv[1]!='resume':
    check=fp(t)
    for row in check:
        if row['kind']=='video' and row['start']>=182346:
            row['comps']=next(x['comps'] for x in before if x['kind']=='video' and x['start']==row['start'])
    assert check==before,'Duplicate changed; stop before replacement'
    tail=[i for i in t.GetItemListInTrack('video',1) if i.GetStart()>=182346]
    assert t.DeleteClips(tail,False)
    for shot in plan['shots']:
        items=mp.AppendToTimeline([dict(mediaPoolItem=media[shot['media']],startFrame=shot['source_start'],endFrame=shot['source_end']+1,mediaType=1,trackIndex=1,recordFrame=shot['record_start'])]); assert items
        i=items[0]; assert i.GetStart()==shot['record_start'] and i.GetEnd()==shot['record_end']
        print('Placed',shot['name'],flush=True)
# Add restrained, editable Fusion push-ins on selected spacious compositions.
effect_indices={24,28,44,70}
slow_indices={94,112,107}
effects=[]
for shot,i in zip(plan['shots'],[i for i in t.GetItemListInTrack('video',1) if i.GetStart()>=182346]):
    if shot['index'] not in effect_indices|slow_indices: continue
    c=i.GetFusionCompByIndex(1) if i.GetFusionCompCount() else i.AddFusionComp(); assert c
    c.Lock()
    try:
        attrs=c.GetAttrs(); start=attrs['COMPN_RenderStart']; end=attrs['COMPN_RenderEnd']
        source=c.FindTool('MediaIn1'); out=c.FindTool('MediaOut1'); assert source and out
        if shot['index'] in slow_indices:
            slow=c.AddTool('TimeStretcher'); assert slow; slow.SetAttrs({'TOOLS_Name':'HalfSpeedMoment'})
            assert slow.ConnectInput('Input',source); assert out.ConnectInput('Input',slow)
            # Use the middle-to-later portion of the reviewed range at half speed.
            offset=round((end-start)*(.15 if shot['index']==107 else .35))
            slow.SourceTime.SetExpression(f'{start+offset} + 0.5 * (time - {start})')
            assert abs(slow.GetInput('SourceTime',end)-(start+offset+.5*(end-start)))<.01
            effects.append(dict(clip=shot['name'],type='half_speed',source_offset_frames=offset))
            continue
        tr=c.FindTool('GentlePushIn') or c.AddTool('Transform'); assert tr; tr.SetAttrs({'TOOLS_Name':'GentlePushIn'})
        assert tr.ConnectInput('Input',source); assert out.ConnectInput('Input',tr)
        amount=.025 if shot['index']==107 else .035
        tr.Size.SetExpression(f'1 + {amount} * (time - {start}) / {max(1,end-start)}')
        a=tr.GetInput('Size',start); b=tr.GetInput('Size',end)
        assert abs(a-1)<.001 and abs(b-1-amount)<.001,(a,b)
        effects.append(dict(clip=shot['name'],type='push_in',start_size=a,end_size=b))
    finally: c.Unlock()
after=fp(t)
assert [x for x in after if x['kind']=='video' and x['start']<182346]==[x for x in before if x['kind']=='video' and x['start']<182346]
assert [x for x in after if x['kind']=='audio']==[x for x in before if x['kind']=='audio']
assert fp(baseline)==before and fp(original)==orig
v=[x for x in after if x['kind']=='video' and x['name']!='Cross Dissolve']
assert all(a['end']==b['start'] for a,b in zip(v,v[1:])); assert v[-1]['end']==188197
assert len(v)==22+len(plan['shots'])
t.SetCurrentTimecode('01:00:46:46'); r.OpenPage('edit'); assert pm.SaveProject()
report=dict(success=True,timeline=t.GetName(),shots=len(v),new_shots=len(plan['shots']),duration_seconds=(t.GetEndFrame()-t.GetStartFrame())/50,shot_duration_range=[min(s['duration'] for s in plan['shots'])/50,max(s['duration'] for s in plan['shots'])/50],effects=effects,opening_preserved=True,song_preserved=True,previous_versions_unchanged=True,gaps=0,slow_motion=True)
(O/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8'); print(json.dumps(report,indent=2),flush=True)

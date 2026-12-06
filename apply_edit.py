import os,sys,json
from pathlib import Path
R=Path(__file__).parent/'edit-analysis'
os.environ['RESOLVE_SCRIPT_LIB']=r'C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll'
sys.path.insert(0,r'C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules')
import DaVinciResolveScript as d
plan=json.loads((R/'cut_plan.json').read_text()); snap=json.loads((R/'snapshot.json').read_text())
r=d.scriptapp('Resolve'); pm=r.GetProjectManager(); p=pm.GetCurrentProject(); mp=p.GetMediaPool()
original=next(p.GetTimelineByIndex(i) for i in range(1,p.GetTimelineCount()+1) if p.GetTimelineByIndex(i).GetUniqueId()==plan['original_timeline_id'])
assert original.GetUniqueId()==plan['original_timeline_id'],'Current timeline changed; refusing'
def fingerprint(t):
    rows=[]
    for kind in ['video','audio','subtitle']:
        for tr in range(1,t.GetTrackCount(kind)+1):
            for item in t.GetItemListInTrack(kind,tr) or []:
                m=item.GetMediaPoolItem()
                rows.append(dict(kind=kind,track=tr,name=item.GetName(),start=item.GetStart(),end=item.GetEnd(),left=item.GetLeftOffset(),right=item.GetRightOffset(),media=m.GetUniqueId() if m else None,props=item.GetProperty(),color=item.GetClipColor(),enabled=item.GetClipEnabled()))
    return rows
before=fingerprint(original)
assert [(x['name'],x['start'],x['end']) for x in before]==[(x['name'],x['start'],x['end']) for x in snap['rows']], 'Timeline changed since analysis'
protected=[x for x in before if x['kind']=='video' and x['start']<plan['protected_end']]
music=[x for x in before if x['name'].endswith('.mp3')]
media={i.GetMediaPoolItem().GetUniqueId():i.GetMediaPoolItem() for i in original.GetItemListInTrack('video',1) if i.GetMediaPoolItem()}
name='Timeline 1 - Music continuation'
existing=[p.GetTimelineByIndex(i) for i in range(1,p.GetTimelineCount()+1) if p.GetTimelineByIndex(i).GetName()==name]
new=existing[0] if existing else original.DuplicateTimeline(name)
assert new,'Duplicate failed'
assert p.SetCurrentTimeline(new),'Cannot activate duplicate'
try:
    for tr in range(1,new.GetTrackCount('audio')+1):
        assert new.SetTrackLock('audio',tr,False),'Could not unlock duplicate audio track'
    assert [x for x in fingerprint(new) if x['kind']=='video' and x['start']<plan['protected_end']]==protected,'Protected opening mismatch'
    delete=[]
    for kind in ['video','audio']:
        for tr in range(1,new.GetTrackCount(kind)+1):
            for item in new.GetItemListInTrack(kind,tr) or []:
                if kind=='video' and item.GetStart()>=plan['protected_end']: delete.append(item)
                elif kind=='audio' and not item.GetName().endswith('.mp3'): delete.append(item)
    assert new.DeleteClips(delete,False),'Cannot remove unfinished tail from duplicate'
    for shot in plan['shots']:
        clips=mp.AppendToTimeline([dict(mediaPoolItem=media[shot['media']],startFrame=shot['source_start'],endFrame=shot['source_end']+1,mediaType=1,trackIndex=1,recordFrame=shot['record_start'])])
        assert clips and len(clips)==1, f"Append failed: {shot['name']}"
        item=clips[0]
        assert item.GetStart()==shot['record_start'] and item.GetEnd()==shot['record_end'],f"Timing mismatch: {shot['name']}"
    after=fingerprint(new)
    leftover=[i for tr in range(1,new.GetTrackCount('audio')+1) for i in (new.GetItemListInTrack('audio',tr) or []) if not i.GetName().endswith('.mp3')]
    if leftover:
        assert new.DeleteClips(leftover,False),'Audio cleanup failed'
    after=fingerprint(new)
    assert [x for x in after if x['kind']=='video' and x['start']<plan['protected_end']]==protected,'Protected opening changed'
    assert [x for x in after if x['kind']=='audio']==music,'Song changed'
    assert fingerprint(original)==before,'Original changed'
    v=[x for x in after if x['kind']=='video' and x['media']]
    assert all(a['end']==b['start'] for a,b in zip(v,v[1:])),'Video gap or overlap'
    assert v[-1]['end']==plan['music_end'],'Ending not aligned'
    assert len(v)==22+len(plan['shots'])
    assert pm.SaveProject(),'Save failed'
    r.OpenPage('edit'); new.SetCurrentTimecode('01:00:46:46')
    report=dict(success=True,timeline=name,timeline_id=new.GetUniqueId(),total_video_shots=len(v),new_shots=len(plan['shots']),duration_seconds=(new.GetEndFrame()-new.GetStartFrame())/50,opening_preserved=True,music_preserved=True,original_unchanged=True,gaps=0)
    (R/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8'); print(json.dumps(report,indent=2),flush=True)
except Exception:
    p.SetCurrentTimeline(original)
    print('Failed; returned to untouched original. Duplicate retained for diagnosis.',flush=True)
    raise

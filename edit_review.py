import os, sys, json, subprocess, io, concurrent.futures
from pathlib import Path
ROOT=Path(__file__).parent/'edit-analysis'
ROOT.mkdir(exist_ok=True)
os.environ['RESOLVE_SCRIPT_LIB']=r'C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll'
sys.path.insert(0,r'C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules')

def snapshot():
    import DaVinciResolveScript as d
    r=d.scriptapp('Resolve'); p=r.GetProjectManager().GetCurrentProject(); t=p.GetCurrentTimeline()
    rows=[]
    for kind in ['video','audio','subtitle']:
        for track in range(1,t.GetTrackCount(kind)+1):
            for ix,i in enumerate(t.GetItemListInTrack(kind,track) or []):
                m=i.GetMediaPoolItem(); prop=m.GetClipProperty() if m else {}
                rows.append(dict(kind=kind,track=track,index=ix,name=i.GetName(),id=i.GetUniqueId(),start=i.GetStart(),end=i.GetEnd(),duration=i.GetDuration(),left=i.GetLeftOffset(),right=i.GetRightOffset(),source_start=i.GetSourceStartFrame(),source_end=i.GetSourceEndFrame(),media=m.GetUniqueId() if m else None,path=prop.get('File Path'),fps=prop.get('FPS'),properties=i.GetProperty(),color=i.GetClipColor(),enabled=i.GetClipEnabled()))
    data=dict(project=p.GetName(),timeline=t.GetName(),id=t.GetUniqueId(),fps=t.GetSetting('timelineFrameRate'),start=t.GetStartFrame(),rows=rows)
    (ROOT/'snapshot.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    return data

def samples():
    from PIL import Image,ImageDraw
    data=json.loads((ROOT/'snapshot.json').read_text()); rows=[x for x in data['rows'] if x['kind']=='video' and x['media']]
    def one(row):
        fps=float(row['fps']); start=float(row['source_start'])/fps; end=float(row['source_end'])/fps
        times=[start+(end-start)*f for f in [.2,.5,.8]]
        imgs=[]
        for j,sec in enumerate(times):
            out=ROOT/f"{row['name']}_{row['index']}_{j}.jpg"
            if not out.exists():
                proc=subprocess.run(['ffmpeg','-v','error','-threads','1','-ss',str(sec),'-i',row['path'],'-frames:v','1','-vf','scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2','-threads','1','-y',str(out)],capture_output=True,timeout=40)
                if proc.returncode: return dict(row=row,error=proc.stderr.decode(errors='replace'))
            imgs.append(str(out))
        return dict(row=row,times=times,images=imgs)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        results=[]
        for n,result in enumerate(ex.map(one,rows)):
            results.append(result)
            if n%10==0: print('Sampled',n+1,'/',len(rows),flush=True)
    (ROOT/'samples.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    for page in range((len(results)+7)//8):
        group=results[page*8:(page+1)*8]; sheet=Image.new('RGB',(960,len(group)*210),(22,22,22)); draw=ImageDraw.Draw(sheet)
        for k,row in enumerate(group):
            if 'images' not in row: continue
            for j,path in enumerate(row['images']):
                sheet.paste(Image.open(path),(j*320,k*210+26))
            draw.text((8,k*210+5),f"{row['row']['index']}  {row['row']['name']}  source seconds: "+' / '.join(f'{x:.2f}' for x in row['times']),fill='white')
        sheet.save(ROOT/f'sheet_{page:02}.jpg')
    print('Sheets ready',flush=True)

def beats():
    import numpy as np, librosa
    data=json.loads((ROOT/'snapshot.json').read_text()); music=next(x for x in data['rows'] if x['name'].endswith('.mp3'))
    raw=subprocess.run(['ffmpeg','-v','error','-i',music['path'],'-f','f32le','-ac','1','-ar','22050','-'],capture_output=True,check=True).stdout
    y=np.frombuffer(raw,dtype='<f4'); onset=librosa.onset.onset_strength(y=y,sr=22050)
    tempo,b=librosa.beat.beat_track(onset_envelope=onset,sr=22050)
    times=librosa.frames_to_time(b,sr=22050); offset=music['source_start']/float(data['fps'])
    original=[x for x in data['rows'] if x['kind']=='video' and x['media'] and x['end']<=182346]
    cuts=[(x['end']-data['start'])/float(data['fps']) for x in original]
    result=dict(tempo=float(np.asarray(tempo).ravel()[0]),source_offset=offset,beats=(times-offset).tolist(),onset_times=librosa.frames_to_time(np.arange(len(onset)),sr=22050).tolist(),onset=onset.tolist(),original_cuts=cuts,cut_beat_distances=[float(np.min(abs(times-offset-c))) for c in cuts],durations=[x['duration']/50 for x in original])
    (ROOT/'beats.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['onset','onset_times','beats']},indent=2),flush=True)

if __name__=='__main__':
    if sys.argv[1]=='snapshot': print(json.dumps(snapshot(),indent=2))
    elif sys.argv[1]=='samples': samples()
    elif sys.argv[1]=='beats': beats()

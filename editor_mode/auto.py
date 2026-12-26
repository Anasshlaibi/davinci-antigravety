"""One command music-driven rough cut for a selected Resolve bin."""
import argparse
import json
import math
import subprocess
import tempfile
import time
from pathlib import Path
from uuid import uuid4

import cv2
import numpy as np

from . import director as d, studio
from .__main__ import describe, live, plan, preview, require, save


def probe(path):
    return json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams",
        "-show_format","-of","json",str(path)],timeout=60))


def inventory(project, pool, items, identity, args):
    require(project.GetName()==args.project,"Unexpected active project")
    width,height=(1080,1920) if not args.landscape else (1920,1080)
    clips={}
    for uid,item in sorted(items.items(),key=lambda pair:pair[1].GetName()):
        if not str(item.GetClipProperty("Frames")).isdigit() or int(item.GetClipProperty("Frames"))<2:
            continue
        source=describe(item)
        path=Path(source["path"])
        if path.name in ("studio-picture.mp4","studio-type.mov") and (path.parent/"grade.json").exists():
            continue
        if path.suffix.lower()==".nev":
            path=path.with_suffix(".MP4")
        require(path.is_file(),f"No MP4 sidecar for {item.GetName()}")
        cap=cv2.VideoCapture(str(path))
        try:
            require(cap.isOpened() and abs(cap.get(5)-source["fps"])<.01
                    and int(cap.get(7))==source["frames"],f"Timing mismatch {path.name}")
            aspect=cap.get(3)/cap.get(4)
        finally:
            cap.release()
        angle=args.rotate
        # Resolve's default scale-to-fit is applied before inspector rotation.
        fitted=min(width/aspect,height)
        w,h=aspect*fitted,fitted
        if angle:
            w,h=h,w
        zoom=max(width/w,height/h)
        st=path.stat()
        clips[f"C{len(clips)+1:04}"]=dict(uid=uid,original=source,path=str(path),fps=source["fps"],
            frames=source["frames"],size=st.st_size,modified=st.st_mtime_ns,angle=angle,zoom=zoom)
    require(clips,"No moving images in current bin")
    fps=identity["fps"]
    return dict(identity=identity,clips=clips,id=uuid4().hex,brief=args.brief,
                target=round(args.seconds*fps),vertical=not args.landscape,prefix="AutoEdit",
                format=dict(timelineResolutionWidth=width,timelineResolutionHeight=height,timelineFrameRate=fps))


def score_audio(pool,job,args):
    from core.beat_detect import BeatDetector
    seconds=job["target"]/job["identity"]["fps"]
    tracks=[]
    effects=[]
    for item in pool.GetCurrentFolder().GetClipList() or []:
        path=Path(item.GetClipProperty("File Path") or ".")
        if path.suffix.lower() not in (".wav",".mp3",".m4a",".aac",".flac") or not path.is_file():
            continue
        if path.stem.lower() in {"mix","music","effects","production"} and (path.parent/"sound.json").exists():
            continue
        length=float(probe(path)["format"]["duration"])
        if length>=seconds:
            tracks.append((length,path))
        elif .08<length<=6:
            effects.append(path)
    if args.music:
        tracks=[(float(probe(args.music)["format"]["duration"]),args.music)]
    require(tracks,"Supply a music file or add one to the selected bin")
    choices=[]
    for length,path in sorted(tracks,key=lambda x:str(x[1]))[:8]:
        if length<seconds:
            continue
        beats=BeatDetector.detect_beats(path)["beats_sec"]
        for offset in [0]+beats[:80]:
            if offset+seconds>length:
                continue
            times=[round(t-offset,3) for t in beats if offset<=t<offset+seconds]
            score=len(times)-abs(len(times)-seconds*1.85)-float(np.std(np.diff(times)) if len(times)>1 else 1)
            choices.append((score,path,offset,times))
    require(choices,"No music long enough")
    _,music,offset,times=max(choices,key=lambda x:x[0])
    effects=args.effect or sorted(effects,key=str)
    return dict(job=job["id"],music=str(music.resolve()),offset=offset,
        effects={p.stem:str(p.resolve()) for p in effects},context=dict(beats=times,
        effects=[p.stem for p in effects],production=False,style=dict(pacing_curve=[])))


def measure(clip,detector):
    cap=cv2.VideoCapture(clip["path"])
    prev=None
    samples=[]
    try:
        for index in range(clip["frames"]):
            require(cap.grab(),"Source decode failed")
            if index%max(1,round(clip["fps"]/6)):
                continue
            ok,img=cap.retrieve()
            require(ok,"Source decode failed")
            if clip["angle"]:
                img=cv2.rotate(img,cv2.ROTATE_90_COUNTERCLOCKWISE if clip["angle"]==90 else cv2.ROTATE_90_CLOCKWISE)
            h,w=img.shape[:2]
            gray=cv2.cvtColor(cv2.resize(img,(round(320*w/max(w,h)),round(320*h/max(w,h)))),cv2.COLOR_BGR2GRAY)
            faces=detector.detectMultiScale(cv2.equalizeHist(gray),1.15,5,minSize=(22,22))
            contrast=min(float(gray.std())/42,1)
            detail=min(cv2.Laplacian(gray,cv2.CV_32F).var()/260,1)
            motion=float(cv2.absdiff(gray,prev).mean()) if prev is not None else 0
            prev=gray
            samples.append([index,contrast,detail,min(motion/11,1),float(len(faces)>0)])
    finally:
        cap.release()
    return np.array(samples)


def rhythm(job,context,pace):
    fps=job["identity"]["fps"]
    end=job["target"]
    markers=[0]
    beats=[round(t*fps) for t in context["beats"]]
    curve={v["phase"]:v["avg_shot_sec"] for v in context["style"]["pacing_curve"]}
    while True:
        progress=markers[-1]/end
        phase="opening" if progress<.25 else "middle" if progress<.75 else "ending"
        hold=curve.get(phase) or pace*(1.25 if phase=="ending" else (.83 if phase=="middle" else 1))
        target=markers[-1]+round(fps*max(.6,min(4,hold)))
        nearby=[b for b in beats if abs(b-target)<=fps*.24 and b>markers[-1]+fps*.45]
        nxt=min(nearby,key=lambda x:abs(x-target)) if nearby else target
        if end-nxt<fps*.85:
            break
        markers.append(nxt)
    return markers+[end]


def choose(job,config,features,pace):
    marks=rhythm(job,config["context"],pace)
    shots=[]
    fps=job["identity"]["fps"]
    for i,(a,b) in enumerate(zip(marks,marks[1:])):
        last=i==len(marks)-2
        candidates=[]
        for key,clip in job["clips"].items():
            rate=clip["fps"]
            size=round((b-a)*rate/fps)
            if round(size*fps/rate)!=b-a:
                continue
            used=[s for s in shots if s["clip"]==key]
            data=features[key]
            for start in range(0,clip["frames"]-size+1,max(1,round(rate/8))):
                stop=start+size
                if any(start<s["out"] and stop>s["in"] for s in used):
                    continue
                seq=data[(data[:,0]>=start)&(data[:,0]<stop)]
                if len(seq)<2:
                    continue
                contrast,detail,motion,face=seq[:,1:].mean(axis=0)
                if contrast<.22 or motion<.038:
                    continue
                score=contrast*.7+detail*.25+motion*(.4 if last else 1.25)+face*(2 if last else .15)
                score-=.3*len(used)+1.1*bool(shots and key==shots[-1]["clip"])
                if last:
                    score-=.35*seq[-1,3]
                candidates.append((score,key,start,stop,float(motion),float(face)))
        require(candidates,"Insufficient nonrepeating motion for requested duration")
        _,key,start,stop,motion,face=max(candidates)
        role="closing hold" if last else ("opening movement" if not i else "rhythmic contrast")
        shot={"clip":key,"in":start,"out":stop,"beat":role,"why":role,
              "evidence":f"motion {motion:.2f}, face fraction {face:.2f}"}
        shots.append(shot)
    effects=list(config["effects"])
    if effects:
        for j,i in enumerate(range(2,len(shots)-1,5)):
            shots[i]["sound"]=dict(effect=effects[j%len(effects)],anchor="cut",offset=-.1,why="Lead into accent")
    edit=dict(job=job["id"],treatment="Movement hook, contrasting sources and a longer closing hold",shots=shots)
    plan(job,edit)
    return edit


def qc(path,job):
    info=probe(path)
    video=next(s for s in info["streams"] if s["codec_type"]=="video")
    require(int(video["nb_frames"])==job["target"],"Unexpected exported frame count")
    require(any(s["codec_type"]=="audio" for s in info["streams"]),"No audio")
    cap=cv2.VideoCapture(str(path))
    try:
        for idx in range(0,job["target"],max(1,round(job["identity"]["fps"]/2))):
            cap.set(1,idx)
            ok,x=cap.read()
            require(ok and x.mean()>3,f"Dark or missing frame {idx}")
    finally:
        cap.release()
    audio=studio.pcm(path,job["target"]/job["identity"]["fps"])
    require(np.std(audio)>.0001,"Silent export")
    return dict(frames=job["target"],width=video["width"],height=video["height"],audio_peak=float(abs(audio).max()))


def deliver(project,timeline,folder,job):
    from core.resolve_bridge import ResolveBridge
    pm,active,current=ResolveBridge().get_project_and_timeline()
    require(active.GetUniqueId()==job["identity"]["project"] and current.GetUniqueId()==timeline.GetUniqueId(),
            "Active edit changed")
    require(pm.SaveProject(),"Unable to save")
    require(not project.IsRenderingInProgress(),"Render in progress")
    name=timeline.GetName()
    require(project.SetCurrentRenderFormatAndCodec("mp4","H264"),"H264 unsupported")
    fmt=job["format"]
    require(project.SetRenderSettings(dict(TargetDir=str(folder.resolve()),CustomName=name,
            SelectAllFrames=True,ExportVideo=True,ExportAudio=True,FormatWidth=fmt["timelineResolutionWidth"],
            FormatHeight=fmt["timelineResolutionHeight"],FrameRate=job["identity"]["fps"],AudioCodec="aac")),
            "Render settings rejected")
    uid=project.AddRenderJob()
    require(uid and project.StartRendering([uid],False),"Render start failed")
    for _ in range(900):
        state=project.GetRenderJobStatus(uid)["JobStatus"]
        if state=="Complete":
            break
        require(state not in ("Failed","Cancelled","Canceled"),state)
        time.sleep(1)
    else:
        raise TimeoutError(uid)
    path=folder/(name+".mp4")
    report=qc(path,job)
    require((report["width"],report["height"])==(fmt["timelineResolutionWidth"],fmt["timelineResolutionHeight"]),
            "Wrong output resolution")
    save(folder/"result.json",dict(report,timeline=name,render_job=uid,file=str(path)))
    print(path,report)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--project",required=True)
    parser.add_argument("--brief",default="Rhythmic movement montage")
    parser.add_argument("--seconds",type=float,default=12)
    parser.add_argument("--pace",type=float,default=1.3)
    parser.add_argument("--rotate",type=int,choices=[-90,0,90],default=0)
    parser.add_argument("--landscape",action="store_true")
    parser.add_argument("--music",type=Path)
    parser.add_argument("--effect",type=Path,action="append")
    parser.add_argument("--reference",type=Path)
    parser.add_argument("--cloud-model")
    parser.add_argument("--upload-proxies-and-mix",action="store_true")
    parser.add_argument("--deliver",action="store_true")
    args=parser.parse_args()
    require(1<=args.seconds<=120 and .6<=args.pace<=4,"Invalid duration or pace")
    require(bool(args.cloud_model)==args.upload_proxies_and_mix,"Cloud mode requires both flags")
    project,pool,items,identity=live()
    job=inventory(project,pool,items,identity,args)
    args.output.mkdir(exist_ok=True,parents=True)
    work=Path(tempfile.mkdtemp(prefix="run-",dir=args.output.resolve()))
    print(work,flush=True)
    save(work/"job.json",job)
    config=score_audio(pool,job,args)
    if args.reference:
        config["context"]["style"]=studio.profile(args.reference)
    save(work/"session.json",config)
    if args.cloud_model:
        ask=d.gemini(args.cloud_model)
        windows=d.windows(job,work)
        require(len(windows)<=20,"Upload window limit exceeded")
        catalog=d.observe(work,job,windows,ask)
        save(work/"catalog.json",catalog)
        d.direct(job,work,catalog,ask,config)
        edit=d.approved(job,work)
        folder=work/("mix-2" if (work/"review-2.json").exists() else "mix-1")
    else:
        detector=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml")
        features={key:measure(clip,detector) for key,clip in job["clips"].items()}
        edit=choose(job,config,features,args.pace)
        folder=work
        save(folder/"picture.json",edit)
        preview(job,edit,folder)
        studio.mix(job,edit,config,folder,next(folder.glob("proof-*.mp4")))
    print("Preview",qc(folder/"review.mp4",job),flush=True)
    if args.deliver:
        timeline=studio.build(job,edit,folder)
        deliver(project,timeline,folder,job)


if __name__=="__main__":
    main()

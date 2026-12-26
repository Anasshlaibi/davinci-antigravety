"""AI editor handoff. Frame ranges are zero-based and end-exclusive."""
import argparse
import json
import math
from pathlib import Path
from uuid import uuid4


def require(condition, message):
    if not condition:
        raise ValueError(message)


def live():
    from core.resolve_bridge import ResolveBridge
    _, project, _ = ResolveBridge().get_project_and_timeline()
    pool = project.GetMediaPool()
    folder = pool.GetCurrentFolder()
    clips = {}
    for item in folder.GetClipList() or []:
        props = item.GetClipProperty()
        if props.get("Resolution") and props.get("File Path"):
            uid = item.GetUniqueId()
            require(uid and uid not in clips, "Missing or duplicate Resolve ID")
            clips[uid] = item
    identity = dict(project=project.GetUniqueId(), folder=folder.GetUniqueId(),
                    fps=float(project.GetSetting("timelineFrameRate")))
    require(identity["project"] and identity["folder"], "Cannot identify project and bin")
    return project, pool, clips, identity


def describe(item):
    props = item.GetClipProperty()
    path = Path(props["File Path"])
    stat = path.stat()
    return dict(path=str(path), size=stat.st_size, modified=stat.st_mtime_ns,
                fps=float(props["FPS"]), frames=int(props["Frames"]))


def strip(info, dest, first, stop):
    import cv2
    from PIL import Image, ImageDraw
    cap = cv2.VideoCapture(info["path"])
    try:
        require(cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS)-info["fps"]) < .01
                and round(cap.get(cv2.CAP_PROP_FRAME_COUNT)) == info["frames"],
                "Need a frame-matched preview or proxy")
        require(0 <= first < stop <= info["frames"], "Invalid preview range")
        sheet = Image.new("RGB", (1200, 600), "#131818")
        draw = ImageDraw.Draw(sheet)
        samples = []
        for i in range(12):
            frame = first + round((stop-first-1)*i/11)
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame)
            ok, image = cap.read()
            require(ok and round(cap.get(cv2.CAP_PROP_POS_FRAMES)) == frame+1,
                    f"Unable to decode frame {frame}")
            thumb = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            thumb.thumbnail((198, 270))
            x, y = i%6*200, i//6*300
            sheet.paste(thumb,(x+(200-thumb.width)//2,y+(270-thumb.height)//2))
            draw.text((x+8,y+275), f"{frame}   {frame/info['fps']:.2f}s",fill="white")
            samples.append(frame)
        sheet.save(dest, quality=92)
        return samples
    finally:
        cap.release()


def save(path, data):
    with path.open("x",encoding="utf8") as f:
        json.dump(data,f,indent=2,ensure_ascii=False)


def scan(folder, brief, seconds):
    _, _, items, identity = live()
    require(items and brief.strip() and math.isfinite(seconds) and seconds>0,
            "Need video clips in current bin, brief and positive duration")
    folder.mkdir(parents=True,exist_ok=False)
    job = dict(identity=identity, brief=brief, target=round(seconds*identity["fps"]),
               clips={}, unavailable={})
    for i,(uid,item) in enumerate(items.items(),1):
        key = f"C{i:04}"
        try:
            clip = describe(item)
            clip["uid"] = uid
            clip["samples"] = strip(clip,folder/f"{key}.jpg",0,clip["frames"])
            job["clips"][key] = clip
        except (ValueError, OSError, KeyError, TypeError, RuntimeError) as e:
            job["unavailable"][key] = [item.GetName(),str(e)]
    job["id"] = uuid4().hex
    save(folder/"job.json",job)
    save(folder/"decisions.json",dict(job=job["id"], treatment="",shots=[]))
    print(len(job["clips"]), "review strips,", len(job["unavailable"]), "unavailable")
    require(job["clips"],"No usable footage. Inspect job.json")


def plan(job, edit):
    require(edit["job"]==job["id"] and edit["treatment"].strip() and edit["shots"],
            "Missing treatment or shots, or wrong job")
    cursor, cuts = 0, []
    for shot in edit["shots"]:
        key = shot["clip"]
        require(key in job["clips"], "Unknown clip")
        clip = job["clips"][key]
        a,b = shot["in"],shot["out"]
        require(type(a) is int and type(b) is int and 0<=a<b<=clip["frames"],
                f"{key} invalid source range")
        require(all(shot.get(k,"").strip() for k in ("beat","evidence","why")),
                f"{key} needs beat, visual evidence and cut rationale")
        require(not any(c["clip"]==key and a<c["out"] and b>c["in"] for c in cuts),
                f"{key} repeats footage")
        length = round((b-a)*job["identity"]["fps"]/clip["fps"])
        require(length>0,"Subframe cut")
        cuts.append(dict(shot,record=cursor,length=length))
        cursor += length
    require(cursor==job["target"],f"Expected {job['target']} timeline frames, got {cursor}")
    return cuts


def source_matches(event, expected):
    """Resolve can truncate fractional-rate source starts by one frame."""
    start = event.GetSourceStartFrame()
    if start == expected:
        return True
    return (start == expected - 1 and callable(getattr(event, "GetLeftOffset", None))
            and event.GetLeftOffset() == expected)


def assemble(job, edit):
    cuts = plan(job,edit)
    project,pool,items,identity = live()
    require(identity==job["identity"],"Project, bin or FPS changed")
    specs=[]
    for cut in cuts:
        clip=job["clips"][cut["clip"]]
        item=items.get(clip["uid"])
        require(item is not None and all(clip.get("original",clip)[k]==v for k,v in describe(item).items()),
                "Source missing or changed. Rescan")
        specs.append(dict(mediaPoolItem=item,startFrame=cut["in"],endFrame=cut["out"],
                          mediaType=1,trackIndex=1))
    name=job.get("prefix","AI_Rough")+"_"+uuid4().hex[:10]
    tl=pool.CreateEmptyTimeline(name)
    require(tl, "Cannot create timeline")
    print("New timeline",name)
    if "format" in job:
        tl.SetSetting("useCustomSettings","1")
        for key,value in job["format"].items():
            tl.SetSetting(key,str(value))
            require(float(tl.GetSetting(key))==float(value),"Unsupported timeline format")
    require(project.SetCurrentTimeline(tl) and
            project.GetCurrentTimeline().GetUniqueId()==tl.GetUniqueId() and
            float(tl.GetSetting("timelineFrameRate"))==identity["fps"],"Timeline mismatch")
    base=tl.GetStartFrame()
    for spec,cut in zip(specs,cuts):
        spec["recordFrame"]=base+cut["record"]
    placed=pool.AppendToTimeline(specs)
    actual=sorted(tl.GetItemListInTrack("video",1) or [],key=lambda x:x.GetStart())
    require(placed and len(placed)==len(actual)==len(cuts),"Partial assembly")
    for event,cut,spec in zip(actual,cuts,specs):
        if "zoom" in job["clips"][cut["clip"]]:
            framing=job["clips"][cut["clip"]]
            for key,value in [("RotationAngle",framing["angle"]),("ZoomX",framing["zoom"]),("ZoomY",framing["zoom"])]:
                event.SetProperty(key,float(value))
                require(abs(event.GetProperty(key)-value)<.001,"Framing failed")
        require(event.GetMediaPoolItem().GetUniqueId()==spec["mediaPoolItem"].GetUniqueId()
                and event.GetStart()==spec["recordFrame"] and event.GetDuration()==cut["length"]
                and source_matches(event,cut["in"]),
                f"Readback mismatch at {cut['clip']}. Inspect {name}")
    print("Verified",len(cuts),"video cuts")
    return tl


def preview(job, edit, folder):
    """Silent motion proof of the proposed sequence, before Resolve writes."""
    import subprocess
    import tempfile
    cuts = plan(job, edit)
    fps = job["identity"]["fps"]
    first = job["clips"][cuts[0]["clip"]]
    import cv2
    cap = cv2.VideoCapture(first["path"])
    vertical = cap.get(cv2.CAP_PROP_FRAME_HEIGHT) > cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    cap.release()
    size = "360:640" if job.get("vertical",vertical) else "640:360"
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        entries = []
        for i, cut in enumerate(cuts):
            clip = job["clips"][cut["clip"]]
            src = Path(clip["path"]).resolve()
            require(src.stat().st_mtime_ns == clip["modified"] and src.stat().st_size == clip["size"],
                    "Source changed since scan")
            filters = (f"scale={size}:force_original_aspect_ratio=decrease,pad={size}:(ow-iw)/2:(oh-ih)/2,"
                       f"setsar=1,fps={fps},tpad=stop_mode=clone:stop_duration=0.1")
            if "zoom" in clip:
                turn = {0:"",90:"transpose=2,",-90:"transpose=1,"}[clip["angle"]]
                filters = turn+f"scale={size}:force_original_aspect_ratio=increase,crop={size},setsar=1,fps={fps},tpad=stop_mode=clone:stop_duration=0.1"
            subprocess.run(["ffmpeg","-v","error","-nostdin","-ss",str(cut["in"]/clip["fps"]),
                            "-i",str(src),"-an","-vf",filters,"-frames:v",str(cut["length"]),
                            "-pix_fmt","yuv420p","-c:v","libx264","-preset","veryfast",f"{i}.mp4"],
                           cwd=temp,check=True,timeout=180)
            entries.append(f"file '{i}.mp4'")
        (Path(temp)/"list.txt").write_text(chr(10).join(entries),encoding="ascii")
        output = folder.resolve()/("proof-"+uuid4().hex[:8]+".mp4")
        subprocess.run(["ffmpeg","-v","error","-nostdin","-f","concat","-i","list.txt",
                        "-c","copy",str(output)],cwd=temp,check=True,timeout=120)
        print(output)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["scan","focus","check","preview","build"])
    parser.add_argument("folder",type=Path)
    parser.add_argument("--brief",default="")
    parser.add_argument("--seconds",type=float,default=30)
    parser.add_argument("--range",nargs=3,metavar=("CLIP","IN","OUT"))
    args=parser.parse_args()
    folder=args.folder
    if args.action=="scan":
        return scan(folder,args.brief,args.seconds)
    job=json.loads((folder/"job.json").read_text(encoding="utf8"))
    if args.action=="focus":
        key,a,b=args.range
        require(key in job["clips"] and key.isalnum(),"Unknown clip")
        return strip(job["clips"][key],folder/f"{key}-{int(a)}-{int(b)}.jpg",int(a),int(b))
    edit=json.loads((folder/"decisions.json").read_text(encoding="utf8"))
    if args.action=="preview":
        return preview(job,edit,folder)
    if args.action=="check":
        print(json.dumps(plan(job,edit),indent=2))
    else:
        assemble(job,edit)


if __name__=="__main__":
    main()

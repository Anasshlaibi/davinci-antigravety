"""Reproducible shot finishing for preview and Resolve render passes."""
import json
import math
import subprocess
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .__main__ import plan, require, save

LOOKS = {"indigo": (1.31, 5), "warm": (1.16, -4), "natural": (1.06, 0)}
MOVES = ("whip", "push", "flash")


def validate(cuts, look):
    require(look in LOOKS,"Unknown look")
    for i,c in enumerate(cuts):
        if c.get("transition"):
            require(i>0 and c["transition"] in MOVES and min(c["length"],cuts[i-1]["length"])>=10,
                    "Use whip, push or flash on a cut with handles of at least ten frames")
        if c.get("title"):
            require(isinstance(c["title"],str) and 0<len(c["title"].strip())<=26 and
                    c["title"].isprintable() and c["length"]>=18,"Invalid title or short hold")


def curves(images,look):
    # Use robust shadows and highlights with a bounded stretch for low-contrast rushes.
    y=np.concatenate([cv2.cvtColor(x,cv2.COLOR_BGR2GRAY).ravel() for x in images])
    low,high=np.percentile(y,[.6,99.6])
    black=min(50,max(0,low-12))
    white=min(255,max(201,high+12))
    x=np.arange(256,dtype=float)
    l=np.interp(x,[0,black+1,black+.22*(white-black),black+.52*(white-black),white,255.01],
                [3,10,54,143,243,252])
    sat,tint=LOOKS[look]
    bias=tint*(1-2*l/255)
    lut=np.stack([l+bias,l,l-bias],axis=1).clip(0,255).astype("uint8").reshape(256,1,3)
    # BGR luma weighting protects neutral fabrics.
    matrix=np.eye(3)*sat+(1-sat)*np.tile([.114,.587,.299],(3,1))
    return lut,matrix.astype("float32"),[float(black),float(white)]


def transition(x,kind,delta):
    strength=max(0,1-abs(delta+.5)/4.5)**2
    h,w=x.shape[:2]
    if kind=="flash":
        return cv2.addWeighted(x,1-.45*strength,x,0,145*strength)
    def scale(f):
        return cv2.warpAffine(x,cv2.getRotationMatrix2D((w/2,h/2),0,f),(w,h),
                              flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    if kind=="whip":
        m=np.float32([[1,0,w*.28*strength*(1 if delta>=0 else -1)],[0,1,0]])
        return cv2.blur(cv2.warpAffine(x,m,(w,h),borderMode=cv2.BORDER_REFLECT_101),
                        (max(1,int(w*.17*strength)),1))
    y=scale(1+.19*strength)
    for f in [.12,.25]:
        y=cv2.addWeighted(y,.7,scale(1+f*strength),.3,0)
    return y


@lru_cache(maxsize=32)
def lettering(text,width,number):
    base=Path("C:/Windows/Fonts")
    u=width/1080
    font=lambda file,sz:ImageFont.truetype(str(base/file),max(8,round(sz*u)))
    canvas=Image.new("RGBA",(width,round(222*u)))
    draw=ImageDraw.Draw(canvas)
    label=font("arialbd.ttf",24)
    size=119
    face=font("impact.ttf",size)
    while face.getlength(text)>.81*width and size>20:
        size-=2
        face=font("impact.ttf",size)
    x=round(75*u)
    draw.rectangle((x,round(22*u),x+round(55*u),round(28*u)),fill="#D5FF59")
    draw.text((x+round(76*u),round(12*u)),f"LOOK   /   {number:02}",font=label,fill="white",anchor="lt")
    draw.text((x,round(57*u)),text,font=face,fill="#FFFDF5",anchor="lt")
    return np.array(canvas)[:,:,[2,1,0,3]]


def graphic(w,h,c,local,index):
    layer=np.zeros((h,w,4),np.uint8)
    if not c.get("title"):
        return layer
    p=min(1,(local+1)/7,(c["length"]-local)/5)
    ease=1-(1-p)**3
    a=lettering(c["title"].strip().upper(),w,index)
    height=min(len(a),int(.31*h))
    if height<len(a):
        a=cv2.resize(a,(w,height))
    y=int(.82*h-height+(1-ease)*.045*h)
    start=max(0,y-height//2)
    layer[start:,:,3]=(np.interp(np.arange(start,h),[start,y+height,h],[0,146,30])*ease).astype("uint8")[:,None]
    area=layer[y:y+height]
    mask=a[:,:,3]>0
    area[mask]=a[mask]
    area[:,:,3]=np.maximum(area[:,:,3],(a[:,:,3]*ease).astype("uint8"))
    area[:,:,3][mask]=(a[:,:,3][mask]*ease).astype("uint8")
    return layer


def encoder(out,w,h,fps,alpha):
    options=(["-c:v","prores_ks","-profile:v","4","-pix_fmt","yuva444p10le","-threads","6"]
             if alpha else ["-c:v","libx264","-preset","veryfast","-crf","14","-pix_fmt","yuv420p"])
    return subprocess.Popen(["ffmpeg","-v","error","-nostdin","-f","rawvideo","-pix_fmt",
        "bgra" if alpha else "bgr24","-s",f"{w}x{h}","-r",fps,"-i","pipe:0","-an",
        *options,str(out)],stdin=subprocess.PIPE)


def finish(job,edit,src,dest,separate=False):
    cuts=plan(job,edit)
    look=edit["look"]
    validate(cuts,look)
    cap=cv2.VideoCapture(str(src))
    w,h=int(cap.get(3)),int(cap.get(4))
    require(cap.isOpened() and int(cap.get(7))==job["target"],"Invalid source render")
    fps=job["identity"]["fps"]
    rate={23.976:"24000/1001",29.97:"30000/1001",59.94:"60000/1001"}.get(fps,str(fps))
    moves=[(c["record"],c["transition"]) for c in cuts if c.get("transition")]
    out=dest/"studio-picture.mp4"
    video=encoder(out,w,h,rate,False)
    alpha=encoder(dest/"studio-type.mov",w,h,rate,True) if separate and any(c.get("title") for c in cuts) else None
    report=[]
    try:
        number=0
        for c in cuts:
            if c.get("title"):
                number+=1
            frames=[]
            for local in range(c["length"]):
                ok,x=cap.read()
                require(ok,"Incomplete source")
                frames.append(x)
                if len(frames)==min(8,c["length"]):
                    lut,matrix,levels=curves([cv2.resize(v,(96,96)) for v in frames],look)
                    report.append(dict(start=c["record"],levels=levels,title=c.get("title"),transition=c.get("transition")))
                    break
            for local in range(c["length"]):
                if local<len(frames):
                    x=frames[local]
                else:
                    ok,x=cap.read()
                    require(ok,"Incomplete source")
                x=cv2.transform(cv2.LUT(x,lut),matrix)
                for at,kind in moves:
                    delta=c["record"]+local-at
                    if -4<=delta<4:
                        x=transition(x,kind,delta)
                if alpha or (not separate and c.get("title")):
                    layer=graphic(w,h,c,local,number)
                    if alpha:
                        alpha.stdin.write(layer.tobytes())
                    else:
                        opacity=layer[:,:,3:4].astype("float32")/255
                        x=(x*(1-opacity)+layer[:,:,:3]*opacity).astype("uint8")
                video.stdin.write(x.tobytes())
    finally:
        cap.release()
        for proc in (video,alpha):
            if proc:
                proc.stdin.close()
        codes=[proc.wait(timeout=120) for proc in (video,alpha) if proc]
    require(not any(codes),"Finish encoder failed")
    save(dest/"grade.json",dict(look=look,shots=report))
    return out

def design(cuts,fx,fps,rate):
    """Shape stereo transients around visual transitions and add a soft closing hit."""
    rng=np.random.default_rng(17)
    cues=[]
    for i,c in enumerate(cuts):
        kind=c.get("transition")
        if not kind and (i!=len(cuts)-1 or i==0):
            continue
        t=np.arange(-round(.18*rate),round(.42*rate))/rate
        center=round(c["record"]*rate/fps)
        t0=center-round(.18*rate)
        start=max(0,t0)
        stop=min(len(fx),t0+len(t))
        impact=np.maximum(0,t)
        low=np.sin(2*np.pi*(51*impact+1.85*(1-np.exp(-32*impact))))*np.exp(-13*impact)
        noise=rng.standard_normal(len(t))
        swish=np.convolve(noise,np.hanning(17)/8,mode="same")-np.convolve(noise,np.hanning(95)/47,mode="same")
        pan=np.clip(.5+2.7*t,.04,.96) if kind=="whip" else np.full_like(t,.5)
        stereo=np.column_stack([np.sqrt(1-pan),np.sqrt(pan)])
        body=low*(.09 if kind=="whip" else .17)
        air=swish*np.exp(-((t+.026)/.094)**2)*(.18 if kind=="whip" else .065)
        cue=body[:,None]+air[:,None]*stereo
        fx[start:stop]+=cue[start-t0:stop-t0]
        cues.append(dict(time=round(center/rate,4),effect=kind or "closing impact",layer="synth"))
    return cues


def meter(path):
    import re
    data=subprocess.run(["ffmpeg","-nostdin","-i",str(path),"-vn","-af",
        "loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json","-f","null","-"],
        capture_output=True,check=True,timeout=120).stderr.decode(errors="replace")
    v=json.loads(re.findall(r'\{[^{}]*"input_i"[^{}]*\}',data)[-1])
    return dict(lufs=float(v["input_i"]),true_peak=float(v["input_tp"]))


def mastering(folder,combined,stems,write):
    test=folder/"pre-master.wav"
    peak=max(float(abs(a).max()) for a in [combined,*stems.values()])
    scale=min(1,.90/max(.001,peak))
    write(test,combined*scale)
    m=meter(test)
    require(math.isfinite(m["lufs"]),"Silent mix")
    gain=scale*10**(min(-16-m["lufs"],-1.8-m["true_peak"],8)/20)
    return min(gain,.84/max(peak,.001))


def deliver(project,tl,work,job,edit):
    from . import auto
    raw=work/"base"
    raw.mkdir()
    auto.deliver(project,tl,raw,job)
    sources=work/"finish"
    sources.mkdir()
    picture=finish(job,edit,raw/(tl.GetName()+".mp4"),sources,True)
    layers=[(picture,"Graded picture + motion")]
    if (sources/"studio-type.mov").exists():
        layers.append((sources/"studio-type.mov","Kinetic type"))
    pool=project.GetMediaPool()
    for track,(file,label) in enumerate(layers,2):
        require(project.GetCurrentTimeline().GetUniqueId()==tl.GetUniqueId(),"Active timeline changed")
        if tl.GetTrackCount("video")<track:
            require(tl.AddTrack("video"),"Track creation failed")
        require(not tl.GetItemListInTrack("video",track),"Occupied track")
        items=pool.ImportMedia([str(file.resolve())])
        require(items and len(items)==1,"Unable to import finish")
        placed=pool.AppendToTimeline([dict(mediaPoolItem=items[0],mediaType=1,trackIndex=track,
                recordFrame=tl.GetStartFrame(),startFrame=0,endFrame=job["target"])])
        actual=tl.GetItemListInTrack("video",track)
        require(placed and len(actual)==1 and actual[0].GetDuration()==job["target"]
                and actual[0].GetStart()==tl.GetStartFrame(),"Finish track mismatch")
        tl.SetTrackName("video",track,label)
    tl.SetTrackName("video",1,"Original picture")
    auto.deliver(project,tl,work,job)
    save(work/"loudness.json",meter(work/(tl.GetName()+".mp4")))

import subprocess
import wave
from unittest.mock import MagicMock

import numpy as np
import pytest

from editor_mode import studio as s
from editor_mode.test_director import fixture


def test_music_solver():
    job=dict(id="music",target=50,identity=dict(fps=25),
             clips={"A":dict(fps=25,frames=100)})
    catalog={str(i):dict(clip="A",a=i*50,b=(i+1)*50,p=i*50+25,evidence="turn") for i in range(2)}
    choice=dict(treatment="rise",sequence=[dict(id=k,seconds=1,beat="rise",why="movement",sync=True)
                                          for k in catalog])
    ctx=dict(beats=[.92],style=dict(pacing_curve=[]))
    cuts=s.plan(job,s.d.conform(job,catalog,choice,ctx))
    assert [c["length"] for c in cuts]==[23,27]
    assert all(c["in"]<=c["peak"]<c["out"] for c in cuts)
    choice["sequence"][0]["sync"]=False
    assert s.plan(job,s.d.conform(job,catalog,choice,ctx))[0]["length"]==25


def run_studio(root):
    job=fixture(root)
    ref=root/"reference.mp4"
    subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i",
        "color=black:s=320x180:r=25:d=5,drawbox=w=iw:h=ih:c=white:t=fill:enable='between(t,1,2.96)+gte(t,4)'",
        "-c:v","libx264",str(ref)],check=True)
    music=root/"bed.wav"
    fx=root/"impact.wav"
    t=np.arange(3*s.RATE)/s.RATE
    pulse=.4*np.sin(2*np.pi*220*t)*np.exp(-9*(t%.5))
    s.write_stem(music,np.column_stack([pulse,pulse]))
    hit=.5*np.sin(2*np.pi*900*t)*np.exp(-24*t)
    s.write_stem(fx,np.column_stack([hit,hit]))
    config=s.prepare(job,root,ref,music,[fx])
    style=config["context"]["style"]
    assert sum(x["shot_count"] for x in style["pacing_curve"])>=3
    assert "source_path" not in style
    catalog={"open":dict(clip="C0001",a=25,p=38,b=55,evidence="yellow center",seconds=1.2),
             "end":dict(clip="C0001",a=65,p=80,b=100,evidence="red right",seconds=1.4)}
    def ask(prompt,video=None):
        if video:
            assert "listen" in prompt
            return dict(accept=True,notes="simulated acceptance")
        assert "pacing_curve" in prompt and "impact" in prompt
        return dict(treatment="build contrast",sequence=[
            dict(id="open",seconds=1,beat="question",why="center"),
            dict(id="end",seconds=1,beat="answer",why="contrast",
                 sound=dict(effect="impact",anchor="cut",why="color changes"))])
    s.d.direct(job,root,catalog,ask,config)
    folder=root/"mix-1"
    report=s.d.read(folder/"sound.json")
    assert report["peak"]<=.881 and report["cues"][0]["time"]==1
    for name in ["music","effects","mix"]:
        with wave.open(str(folder/(name+".wav"))) as f:
            assert f.getnframes()==96000 and f.getnchannels()==2
    effect=s.pcm(folder/"effects.wav",2)
    assert not np.any(effect[:48000]) and np.max(effect[48000:])>.2
    assert s.pcm(folder/"review.mp4",2).shape==(96000,2)
    return job,folder


def test_mixed_cut(tmp_path,monkeypatch):
    job,folder=run_studio(tmp_path)
    edit=s.d.approved(job,tmp_path)
    project,pool,tl=MagicMock(),MagicMock(),MagicMock()
    monkeypatch.setattr(s,"assemble",lambda *args:tl)
    monkeypatch.setattr(s,"live",lambda:(project,pool,{},job["identity"]))
    project.GetCurrentTimeline.return_value=tl
    tl.GetStartFrame.return_value=90000
    tl.GetTrackCount.return_value=1
    item,event=MagicMock(),MagicMock()
    pool.ImportMedia.return_value=[item]
    event.GetStart.return_value=90000
    event.GetDuration.return_value=50
    event.GetMediaPoolItem.return_value=item
    tl.GetItemListInTrack.return_value=[event]
    s.build(job,edit,folder)
    assert [call.args[0][0]["trackIndex"] for call in pool.AppendToTimeline.call_args_list]==[1,2]
    event.GetDuration.return_value=49
    with pytest.raises(ValueError,match="readback"):
        s.build(job,edit,folder)

def test_reference_story(tmp_path):
    fixture(tmp_path)
    def ask(prompt,video=None):
        if video:
            assert video.is_file()
            return dict(observations="Change at 2.5s")
        assert "Change at 2.5s" in prompt
        return dict(opening="hold",progression="shift",payoff="reveal",
                    sound="unknown",transitions="contrast")
    result=s.narrative(tmp_path/"test.mp4",tmp_path,ask)
    assert result["payoff"]=="reveal"

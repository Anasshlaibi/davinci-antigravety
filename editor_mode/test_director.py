import json
import subprocess

import pytest
from editor_mode import director as d


def fixture(folder):
    file = folder/"test.mp4"
    subprocess.run(["ffmpeg","-loglevel","error","-f","lavfi","-i",
        "color=navy:s=320x180:r=25:d=4","-vf",
        "drawbox=x=110:y=40:w=100:h=100:color=yellow:t=fill:enable='between(t,1,2.3)',drawbox=x=210:y=40:w=80:h=100:color=red:t=fill:enable='gte(t,2.5)'",
        "-c:v","libx264",str(file)],check=True)
    info=file.stat()
    job=dict(id="sim",identity=dict(fps=25),brief="Show yellow then red",target=50,
             clips={"C0001":dict(path=str(file.resolve()),size=info.st_size,modified=info.st_mtime_ns,
                                 frames=100,fps=25)})
    d.save(folder/"job.json",job)
    return job


def test_review(tmp_path):
    job=fixture(tmp_path)
    records=d.windows(job,tmp_path)
    moments=[dict(start=1,peak=1.5,end=2.2,evidence="yellow center"),
             dict(start=2.5,peak=3.2,end=4,evidence="red right")]
    catalog=d.observe(tmp_path,job,records,lambda p,v: dict(moments=moments))
    def choice(keys):
        return dict(treatment="contrast",sequence=[dict(id=k,seconds=1,beat="reveal",why="contrast") for k in keys])
    replies=iter([choice(reversed(catalog)),dict(accept=False,notes="Reverse at 1s"),
                  choice(catalog),dict(accept=True,notes="Yellow then red")])
    d.direct(job,tmp_path,catalog,lambda *args: next(replies))
    cuts=d.plan(job,d.read(tmp_path/"accepted.json"))
    assert [c["record"] for c in cuts]==[0,25]
    assert [c["peak"] for c in cuts]==[38,80]
    assert len(list(tmp_path.glob("proof-*.mp4")))==2
    assert not (tmp_path/"decisions.json").exists()
    assert d.approved(job,tmp_path)["job"]=="sim"
    (tmp_path/"review-2.json").write_text(json.dumps(dict(accept=False)))
    with pytest.raises(ValueError,match="accepted"):
        d.approved(job,tmp_path)
    with pytest.raises(ValueError):
        d.conform(job,catalog,choice(list(catalog)[:1]))
    with pytest.raises(ValueError,match="repeats"):
        d.conform(job,catalog,choice(["W0001-0"]*2))


if __name__=="__main__":
    import tempfile
    from pathlib import Path
    root=Path(tempfile.mkdtemp(dir=Path.cwd()))
    print(root)
    d.windows(fixture(root),root)

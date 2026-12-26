from unittest.mock import MagicMock
import pytest
from editor_mode import __main__ as editor


@pytest.fixture
def proposal():
    job=dict(id="test",target=25,identity=dict(fps=25),
             clips={"A":dict(frames=100,fps=50,uid="one")})
    shot=dict(clip="A", beat="hook", evidence="door opens",why="cut on motion")
    edit=dict(job="test",treatment="reveal",shots=[dict(shot,**{"in":10,"out":60})])
    return job,edit


@pytest.mark.parametrize("change", [{"in":-1},{"out":101},{"out":59},{"why":""},{"clip":"B"}])
def test_invalid(proposal,change):
    j,e=proposal
    e["shots"][0].update(change)
    with pytest.raises(ValueError):
        editor.plan(j,e)


def test_repeats(proposal):
    j,e=proposal
    e["shots"]*=2
    with pytest.raises(ValueError,match="repeats"):
        editor.plan(j,e)


def test_empty(proposal):
    j,e=proposal
    e["shots"]=[]
    with pytest.raises(ValueError):
        editor.plan(j,e)


def test_build(proposal,monkeypatch):
    j,e=proposal
    project,pool,item,event=[MagicMock() for _ in range(4)]
    identity={"fps":24}
    monkeypatch.setattr(editor,"live",lambda:(project,pool,{"one":item},identity))
    monkeypatch.setattr(editor,"describe",lambda x:dict(frames=100,fps=50))
    with pytest.raises(ValueError,match="changed"):
        editor.assemble(j,e)
    pool.CreateEmptyTimeline.assert_not_called()
    identity["fps"]=25
    tl=pool.CreateEmptyTimeline.return_value
    project.GetCurrentTimeline.return_value=tl
    tl.GetStartFrame.return_value=90000
    tl.GetSetting.return_value="25"
    pool.AppendToTimeline.return_value=[event]
    tl.GetItemListInTrack.return_value=[event]
    event.GetMediaPoolItem.return_value=item
    event.GetStart.return_value=90000
    event.GetDuration.return_value=25
    event.GetSourceStartFrame.return_value=10
    editor.assemble(j,e)
    spec=pool.AppendToTimeline.call_args.args[0][0]
    assert (spec["recordFrame"],spec["startFrame"],spec["endFrame"])==(90000,10,60)
    event.GetDuration.return_value=26
    with pytest.raises(ValueError,match="Readback"):
        editor.assemble(j,e)


def test_strip(tmp_path):
    import cv2
    import numpy as np
    path=str(tmp_path/"source.avi")
    writer=cv2.VideoWriter(path,cv2.VideoWriter_fourcc(*"MJPG"),25,(320,180))
    for i in range(25):
        writer.write(np.full((180,320,3),i*10,dtype=np.uint8))
    writer.release()
    output=tmp_path/"review.jpg"
    samples=editor.strip(dict(path=path,fps=25,frames=25),output,4,21)
    assert samples[0]==4 and samples[-1]==20 and output.exists()
    stat=__import__("pathlib").Path(path).stat()
    job=dict(id="x",identity=dict(fps=25),target=17,clips={"A":dict(path=path,fps=25,
        frames=25,size=stat.st_size,modified=stat.st_mtime_ns)})
    edit=dict(job="x",treatment="rise",shots=[dict(clip="A",beat="rise",evidence="brightens",
        why="end on white",**{"in":4,"out":21})])
    editor.preview(job,edit,tmp_path)
    cap=cv2.VideoCapture(str(next(tmp_path.glob("proof-*.mp4"))))
    assert cap.get(cv2.CAP_PROP_FRAME_COUNT)==17
    cap.release()

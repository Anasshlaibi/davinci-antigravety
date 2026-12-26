import numpy as np
import pytest
from editor_mode.auto import choose,rhythm
from editor_mode.__main__ import plan


def test_automatic_montage():
    job=dict(id="demo",target=240,identity=dict(fps=24),clips={k:dict(fps=24,frames=200) for k in "ABCD"})
    cfg=dict(context=dict(beats=[1.25,2.5,4],style=dict(pacing_curve=[])),effects={"tone":"test"})
    data={k:np.array([[f, .8,.6,.5,float(k=="D")] for f in range(0,200,4)]) for k in "ABCD"}
    edit=choose(job,cfg,data,1.3)
    shots=plan(job,edit)
    assert shots[0]["length"]==30 and shots[-1]["clip"]=="D"
    assert sum(s["length"] for s in shots)==240 and shots[2]["sound"]["effect"]=="tone"
    for seq in data.values():
        seq[:,3]=0
    with pytest.raises(ValueError,match="Insufficient"):
        choose(job,cfg,data,1.3)

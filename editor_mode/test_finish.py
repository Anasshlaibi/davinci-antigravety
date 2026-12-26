import numpy as np
import pytest
from editor_mode import finish as f


def test_type_and_looks():
    x=np.tile(np.arange(80,180,dtype=np.uint8),(64,1))
    img=np.stack([x,x,x],axis=2)
    lut,_,levels=f.curves([img],"indigo")
    assert lut[80,0,0]>lut[80,0,2] and levels[0]<=50
    c=dict(title="DENIM",length=33)
    a=f.graphic(360,640,c,0,1)
    b=f.graphic(360,640,c,10,1)
    assert a[:,:,3].sum()<b[:,:,3].sum() and not b[:240,:,3].any()
    for kind in f.MOVES:
        assert not np.array_equal(f.transition(img,kind,0),img)


def test_sound_and_reject_invalid_transition():
    cuts=[dict(record=0,length=24),dict(record=24,length=24,transition="whip")]
    f.validate(cuts,"warm")
    x=np.zeros((96000,2),dtype=np.float32)
    cues=f.design(cuts,x,24,48000)
    assert cues[0]["time"]==1 and abs(x).max()>.05
    assert not np.array_equal(x[:,0],x[:,1])
    assert not x[:32000].any()
    with pytest.raises(ValueError):
        f.validate(cuts[1:],"natural")

"""Shared temporal CNN for all eleven simulated upper-limb exercises."""
from pathlib import Path
import numpy as np
from multilabel import LABELS,forward
from learning import patches,window
from acquisition import CHANNELS
import arm

MODEL=Path(__file__).with_name("whole_arm.npz")
VERSION="whole-arm-v4"

def inputs(fs,rx):
    data=window(fs)
    p=rx["primary"]
    if p not in arm.PRESETS:raise ValueError("Unknown exercise")
    t=np.array([f.time for f in fs])
    y=np.array([f.samples[p].calibrated for f in fs],float)
    if not np.isfinite(y).all():raise ValueError("Missing movement")
    grid=np.linspace(t[0],t[-1],32)
    motion=np.interp(grid,t,y)/rx["target"]
    chest=data[:,list(CHANNELS).index("chest_gyro_y")]
    duration=(t[-1]-t[0])/rx["tempo"]
    # A shared representation across degrees, relative pressure and derived motion.
    return np.column_stack([motion,np.gradient(motion),chest*rx["tempo"],
        (grid-t[0])/rx["tempo"],np.tile([duration,rx["range_tol"],rx["tempo_tol"]],(32,1))])

def predict_arm(fs,rx):
    with np.load(MODEL,allow_pickle=False) as m:
        if str(m["version"])!=VERSION or list(m["labels"])!=list(LABELS) or list(m["exercises"])!=list(arm.PRESETS):
            raise ValueError("Wrong checkpoint")
        x=patches(((inputs(fs,rx)-m["mu"])/m["sd"])[None])
        scores=forward(x,*[m[k] for k in ("k","b","w","h")])[0][0]
        return dict(zip(LABELS,map(float,scores)))

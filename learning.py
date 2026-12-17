"""CPU Conv1D, ReLU, regional average pooling and softmax classifier."""
from pathlib import Path
import numpy as np
from acquisition import CHANNELS,LABELS

MODEL=Path(__file__).with_name("movement.npz")
def window(frames):
    timestamps=np.array([f.time for f in frames])
    values=np.array([[f.samples[c].calibrated for c in CHANNELS] for f in frames],dtype=float)
    if len(frames)<3 or not np.isfinite(values).all() or np.any(np.diff(timestamps)<=0):
        raise ValueError("Incomplete or unordered model window")
    grid=np.linspace(timestamps[0],timestamps[-1],32)
    return np.stack([np.interp(grid,timestamps,col) for col in values.T],axis=-1)

def patches(x):
    return np.lib.stride_tricks.sliding_window_view(x,3,axis=1).reshape(len(x),30,-1)

def forward(p,k,b,w,h):
    z=p@k+b
    pooled=np.maximum(z,0).reshape(len(p),5,6,-1).mean(axis=2).reshape(len(p),-1)
    logits=pooled@w+h
    ex=np.exp(logits-logits.max(axis=1,keepdims=True))
    return ex/ex.sum(axis=1,keepdims=True),pooled,z

def predict(frames):
    with np.load(MODEL,allow_pickle=False) as m:
        if list(m["channels"])!=list(CHANNELS) or list(m["labels"])!=list(LABELS): raise ValueError("Checkpoint schema mismatch")
        p=patches((window(frames)[None]-m["mu"])/m["sd"])
        probs=forward(p,*[m[key] for key in ("k","b","w","h")])[0][0]
        return dict(zip(LABELS,map(float,probs)))

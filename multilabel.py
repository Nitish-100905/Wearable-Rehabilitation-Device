"""Prescription-conditioned Conv1D with independent binary outputs."""
from pathlib import Path
import numpy as np
from acquisition import CHANNELS
from learning import window,patches

MODEL=Path(__file__).with_name("multilabel.npz")
LABELS=("short","far","fast","slow","irregular","compensatory")
def features(frames,primary,target,tempo):
    data=window(frames)
    relative=data[:,list(CHANNELS).index(primary)]/target
    duration=(frames[-1].time-frames[0].time)/tempo
    return np.column_stack((data,relative,np.full(len(data),duration)))

def forward(p,k,b,w,h):
    z=p@k+b
    pool=np.maximum(z,0).reshape(len(p),5,6,-1).mean(axis=2).reshape(len(p),-1)
    logits=np.clip(pool@w+h,-40,40)
    return 1/(1+np.exp(-logits)),pool,z

def predict(frames,rx):
    with np.load(MODEL,allow_pickle=False) as m:
        if list(m["channels"])!=list(CHANNELS) or list(m["labels"])!=list(LABELS):raise ValueError("Checkpoint schema mismatch")
        x=features(frames,rx["primary"],rx["target"],rx["tempo"])
        p=patches(((x-m["mu"])/m["sd"])[None])
        scores=forward(p,*[m[key] for key in ("k","b","w","h")])[0][0]
        return dict(zip(LABELS,map(float,scores)))

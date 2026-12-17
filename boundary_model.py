"""Fine-tune range/tempo heads using CNN logits and prescription-relative measurements."""
from pathlib import Path
import numpy as np
from multilabel import MODEL,LABELS,features,forward,patches

CANDIDATE=Path(__file__).with_name("multilabel_boundary.npz")

def representation(frames,rx,m):
    x=features(frames,rx["primary"],rx["target"],rx["tempo"])
    p=patches(((x-m["mu"])/m["sd"])[None])
    scores=forward(p,*[m[n] for n in ("k","b","w","h")])[0][0]
    values=[f.samples[rx["primary"]].calibrated for f in frames]
    span=(max(values)-min(values))/rx["target"]
    duration=(frames[-1].time-frames[0].time)/rx["tempo"]
    ratios=np.array([span,span,duration,duration])
    limits=np.array([1-rx["range_tol"],1+rx["range_tol"],1-rx["tempo_tol"],1+rx["tempo_tol"]])
    margins=(ratios-limits)*[-1,1,-1,1]
    logit=np.log(scores[:4].clip(1e-9,1)/((1-scores[:4]).clip(1e-9,1)))
    return np.column_stack([margins*100,logit/8,np.ones(4)]),scores

def sigmoid(v):return 1/(1+np.exp(-np.clip(v,-45,45)))

def predict_pair(frames,rx):
    with np.load(CANDIDATE,allow_pickle=False) as m:
        x,old=representation(frames,rx,m)
        new=old.copy()
        new[:4]=sigmoid((x*m["heads"]).sum(axis=1))
        return dict(zip(LABELS,map(float,new))),dict(zip(LABELS,map(float,old)))

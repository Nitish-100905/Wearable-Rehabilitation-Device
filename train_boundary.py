import json
import numpy as np
from acquisition import simulate
from assessment import cycles
from boundary_model import representation,sigmoid,CANDIDATE,MODEL

def samples(groups,checkpoint):
    X=[];Y=[];old=[]
    for group in groups:
        rng=np.random.default_rng(910000+group)
        for i in range(36):
            primary=str(rng.choice(["elbow","palm","index"]))
            target=rng.uniform(.5,1) if primary=="palm" else rng.uniform(45,85)
            tempo=rng.uniform(1.6,2.8)
            amp=(.84 if i%2==0 else 1.25)+rng.uniform(-.10,.10)
            rate=(.80 if (i//2)%2==0 else 1.55)+rng.uniform(-.14,.14)
            shape=i%7==0;trunk=i%5==0
            fs=list(simulate(primary,target*amp,1,tempo*rate,int(rng.choice([25,32,40])), "incorrect" if shape else "correct",int(rng.integers(2**30)),noise=rng.uniform(.002,.022),compensation=float(trunk)))
            rx=dict(primary=primary,target=target,tempo=tempo,range_tol=.2,tempo_tol=.32)
            for a,b in cycles(fs,primary,target):
                x,base=representation(fs[a:b+1],rx,checkpoint)
                v=[f.samples[primary].calibrated for f in fs[a:b+1]]
                span=max(v)-min(v);duration=fs[b].time-fs[a].time
                Y.append([span<.8*target,span>1.2*target,duration<.68*tempo,duration>1.32*tempo,shape,trunk])
                X.append(x);old.append(base)
    return np.array(X),np.array(Y),np.array(old)

def train():
    with np.load(MODEL) as file:base=dict(file)
    x,y,_=samples(range(100,130),base)
    v,vy,_=samples(range(200,206),base)
    heads=np.zeros((4,3));heads[:,1]=8
    best=float("inf")
    for epoch in range(600):
        prob=sigmoid((x*heads).sum(axis=2))
        heads-=.12*((prob-y[:,:4])[:,:,None]*x).mean(axis=0)
        vp=sigmoid((v*heads).sum(axis=2)).clip(1e-10,1-1e-10)
        loss=-np.where(vy[:,:4],np.log(vp),np.log1p(-vp)).mean()
        if loss<best:best=loss;np.savez(CANDIDATE,**base,heads=heads)
    tx,ty,old=samples(range(300,312),base)
    with np.load(CANDIDATE) as m:new=old.copy();new[:,:4]=sigmoid((tx*m["heads"]).sum(axis=2))
    def stats(scores):
        pred=scores>=.5
        return dict(exact_six=int((pred==ty).all(axis=1).sum()),mismatches=(pred!=ty).sum(0).tolist())
    result=dict(train=len(x),validation=len(v),fresh=len(tx),positive_counts=ty.sum(axis=0).tolist(),old=stats(old),new=stats(new),labels=base["labels"].tolist(),reference="Measured prescription cutoffs for range and active-window tempo; generator settings for waveform and chest",frozen="v1 convolutional backbone and waveform/chest heads")
    CANDIDATE.with_suffix(".json").write_text(json.dumps(result,indent=2))
    print(result)
if __name__=="__main__":train()

"""Train on independently varied range, rate, waveform and trunk movement."""
import itertools,json,zipfile
from pathlib import Path
import numpy as np
from multilabel import MODEL,LABELS,features,forward,patches
from acquisition import CHANNELS,simulate
from assessment import cycles

def timing_prior():
    ratios=[]
    with zipfile.ZipFile(Path(__file__).parent/"data/public/uci730.zip") as archive:
        for name in sorted(n for n in archive.namelist() if n.endswith("template_times.txt")):
            rows=np.loadtxt(archive.open(name),delimiter=";",skiprows=1)
            durations={int(k):(b-a)/25 for k,a,b in rows}
            ratios.append(durations[2]/durations[1])
    return np.array(ratios)

def dataset(groups,ratios):
    x,y=[],[]
    for subject in groups:
        rng=np.random.default_rng(1729+subject)
        gain=rng.uniform(.96,1.04)
        for amp,rate,shape,trunk in itertools.product(range(3),range(3),range(2),range(2)):
            primary=str(rng.choice(("elbow","index","palm")))
            target=rng.uniform(.45,1) if primary=="palm" else rng.uniform(40,90)
            tempo=rng.uniform(1.6,2.6)
            amplitude=target*gain*(rng.uniform(.45,.75),rng.uniform(.91,1.12),rng.uniform(1.32,1.55))[amp]
            factor=(np.clip(rng.choice(ratios)*rng.uniform(.9,1.1),.44,.66),rng.uniform(.92,1.09),rng.uniform(1.45,1.85))[rate]
            frames=list(simulate(primary,amplitude,1,tempo*factor,int(rng.choice([25,32,40])),"incorrect" if shape else "correct",int(rng.integers(2**30)),noise=rng.uniform(.002,.018),drift=rng.uniform(-.002,.002),compensation=trunk*rng.uniform(.65,1.15)))
            for a,b in cycles(frames,primary,target):
                x.append(features(frames[a:b+1],primary,target,tempo))
                y.append([amp==0,amp==2,rate==0,rate==2,shape,trunk])
    return np.array(x),np.array(y,float)

def train():
    ratios=timing_prior()
    splits=[dataset(groups,ratios) for groups in (range(36),range(36,44),range(44,54))]
    (x,y),(vx,vy),(tx,ty)=splits
    mu=x.mean(axis=(0,1));sd=x.std(axis=(0,1)).clip(.015)
    p,v,t=[patches((z-mu)/sd) for z in (x,vx,tx)]
    rng=np.random.default_rng(613)
    k=rng.normal(0,.07,(p.shape[-1],32));b=np.zeros(32)
    w=rng.normal(0,.07,(160,6));h=np.zeros(6)
    best=float("inf")
    for epoch in range(100):
        for ids in np.array_split(rng.permutation(len(y)),32):
            prob,pool,z=forward(p[ids],k,b,w,h)
            grad=(prob-y[ids])/len(ids)
            dz=np.repeat((grad@w.T).reshape(len(ids),5,32)/6,6,axis=1)*(z>0)
            k-=.035*p[ids].reshape(-1,k.shape[0]).T@dz.reshape(-1,32)
            b-=.035*dz.sum(axis=(0,1));w-=.035*pool.T@grad;h-=.035*grad.sum(axis=0)
        val=forward(v,k,b,w,h)[0].clip(1e-9,1-1e-9)
        loss=-(vy*np.log(val)+(1-vy)*np.log1p(-val)).mean()
        if loss<best:
            best=loss;np.savez(MODEL,k=k,b=b,w=w,h=h,mu=mu,sd=sd,labels=LABELS,channels=list(CHANNELS))
    with np.load(MODEL) as m:pred=forward(t,*[m[a] for a in ("k","b","w","h")])[0]>=.5
    tp=(pred*ty).sum(0);precision=tp/pred.sum(0).clip(1);recall=tp/ty.sum(0).clip(1)
    exact=(pred==ty).all(1);both=(ty[:,0]*ty[:,2]).astype(bool)
    result=dict(source="simulated sensor recordings; UCI template-duration ratios guide fast simulation",subject_counts=[36,8,10],windows=[len(y),len(vy),len(ty)],labels=LABELS,threshold=.5,exact_sets=int(exact.sum()),test_total=len(ty),short_fast_examples=int(both.sum()),short_fast_both_detected=int((pred[both,0]&pred[both,2]).sum()),short_fast_exact_sets=int(exact[both].sum()),precision=precision.tolist(),recall=recall.tolist(),f1=(2*precision*recall/(precision+recall).clip(1e-9)).tolist(),uci_fast_duration_ratio_median=float(np.median(ratios)))
    MODEL.with_suffix(".json").write_text(json.dumps(result,indent=2))
    print(result)
if __name__=="__main__":train()

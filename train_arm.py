import json
import numpy as np
from acquisition import simulate
from assessment import cycles
from whole_arm import MODEL,VERSION,inputs,arm,patches,forward,LABELS

def sample(seed,n):
    rng=np.random.default_rng(seed)
    X=[];Y=[];keys=[];near=[]
    for p,(_,base) in arm.PRESETS.items():
        for i in range(n):
            target=base*rng.uniform(.75,1.12)
            tempo=rng.uniform(1.5,2.9)
            rt,pt=(.2,.32) if i%3 else (rng.uniform(.15,.25),rng.uniform(.25,.37))
            rx=dict(primary=p,target=target,tempo=tempo,range_tol=rt,tempo_tol=pt)
            amp=rng.uniform(.48,1.55);period=rng.uniform(.54,1.87)
            if i%2:
                amp=1.04+rng.choice([-rt,rt])+rng.uniform(-.09,.09)
                period=(1+rng.choice([-pt,pt]))/.85+rng.uniform(-.13,.13)
            if i%10==0:amp=period=1.
            shape=rng.random()<.22;trunk=rng.random()<.24
            fs=list(simulate(p,target*amp,1,tempo*period,int(rng.choice([25,25,32,40])),
                "incorrect" if shape else "correct",int(rng.integers(2**30)),noise=rng.uniform(.002,.018),
                compensation=rng.uniform(.6,1.) if trunk else 0.))
            for a,b in cycles(fs,p,target):
                rep=fs[a:b+1]
                X.append(inputs(rep,rx));keys.append(p)
                values=[f.samples[p].calibrated for f in rep]
                span=(max(values)-min(values))/target;dt=(rep[-1].time-rep[0].time)/tempo
                Y.append([span<1-rt,span>1+rt,dt<1-pt,dt>1+pt,shape,trunk])
                near.append(min(abs(abs(span-1)-rt),abs(abs(dt-1)-pt))<=.03)
    return np.array(X),np.array(Y,float),np.array(keys),np.array(near)

def train():
    x,y,*_=sample(417301,320);v,vy,*_=sample(417302,60)
    print('Generated',len(y),len(vy),flush=True)
    mu=x.mean(axis=(0,1));sd=x.std(axis=(0,1)).clip(.01)
    norm=lambda X: patches((X-mu)/sd)
    p=norm(x);vp=norm(v);rng=np.random.default_rng(330)
    k=rng.normal(0,.06,(p.shape[-1],40));b=np.zeros(40);w=rng.normal(0,.06,(200,6));h=np.zeros(6)
    params=[k,b,w,h];mom=[np.zeros_like(q) for q in params];var=[z.copy() for z in mom]
    best=float("inf");step=0
    for epoch in range(85):
        for ids in np.array_split(rng.permutation(len(y)),48):
            batch=p[ids];prob,pool,z=forward(batch,k,b,w,h)
            grad=(prob-y[ids])/len(ids)
            dz=np.repeat((grad@w.T).reshape(len(ids),5,40)/6,6,axis=1)*(z>0)
            grads=[batch.reshape(-1,k.shape[0]).T@dz.reshape(-1,40),dz.sum(axis=(0,1)),pool.T@grad,grad.sum(0)]
            step+=1
            for j,(param,g) in enumerate(zip(params,grads)):
                mom[j]=.9*mom[j]+.1*g;var[j]=.999*var[j]+.001*g*g
                param-=.0025*(mom[j]/(1-.9**step))/(np.sqrt(var[j]/(1-.999**step))+1e-8)
        pred=forward(vp,k,b,w,h)[0].clip(1e-10,1-1e-10)
        loss=-np.where(vy,np.log(pred),np.log1p(-pred)).mean()
        if loss<best:
            best=loss;np.savez(MODEL,k=k,b=b,w=w,h=h,mu=mu,sd=sd,version=VERSION,exercises=list(arm.PRESETS),labels=LABELS)
    test,truth,keys,near=sample(417303,100)
    with np.load(MODEL) as m:
        pred=forward(patches((test-m["mu"])/m["sd"]),*[m[k] for k in ("k","b","w","h")])[0]>=.5
    def metrics(mask):
        a=pred[mask];b=truth[mask].astype(bool)
        tp=(a&b).sum(0)
        return dict(n=len(b),exact=int((a==b).all(1).sum()),errors=(a!=b).sum(0).tolist(),
            f1=(2*tp/np.maximum(1,a.sum(0)+b.sum(0))).round(4).tolist())
    report=dict(version=VERSION,source="simulation only",training=len(y),validation=len(vy),
        seeds=[417301,417302,417303],labels=LABELS,test=metrics(keys!=""),near=metrics(near),
        multiple=metrics(truth.sum(1)>=2),exercises={p:metrics(keys==p) for p in arm.PRESETS})
    MODEL.with_suffix(".json").write_text(json.dumps(report,indent=2))
    print(report)
if __name__=="__main__":train()

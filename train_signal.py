import json
import numpy as np
from acquisition import simulate,CHANNELS
from assessment import cycles
from multilabel import forward,patches,LABELS
from boundary_model import representation,sigmoid,CANDIDATE
from signal_model import inputs,MODEL

def sample(groups,reference=None):
    X=[];Y=[];legacy=[];boundary=[]
    for subject in groups:
        rng=np.random.default_rng(771032+subject)
        for i in range(48):
            primary=str(rng.choice(["palm","index","elbow"]))
            target=rng.uniform(.4,1.) if primary=="palm" else rng.uniform(40,90)
            tempo=rng.uniform(1.6,2.8)
            rt,pt=(.2,.32) if i%3 or reference is not None else (rng.uniform(.15,.25),rng.uniform(.25,.37))
            rx=dict(primary=primary,target=target,tempo=tempo,range_tol=rt,tempo_tol=pt)
            amp=rng.uniform(.5,1.50) if i%5==0 else (1.045+rt*(-1 if i%2==0 else 1)+rng.uniform(-.10,.10))
            rate=rng.uniform(.55,1.80) if i%5==0 else (1+pt*(-1 if (i//2)%2==0 else 1))/ .85+rng.uniform(-.14,.14)
            shape=rng.random()<.22;trunk=rng.random()<.22
            fs=list(simulate(primary,target*amp,1,tempo*rate,int(rng.choice([25,32,40])),"incorrect" if shape else "correct",int(rng.integers(2**30)),noise=rng.uniform(.002,.02),compensation=float(trunk)))
            for a,b in cycles(fs,primary,target):
                rep=fs[a:b+1]
                X.append(inputs(rep,rx))
                vals=[f.samples[primary].calibrated for f in rep]
                span=max(vals)-min(vals);dt=rep[-1].time-rep[0].time
                Y.append([span<target*(1-rt),span>target*(1+rt),dt<tempo*(1-pt),dt>tempo*(1+pt),shape,trunk])
                if reference is not None:
                    margin,old=representation(rep,rx,reference)
                    new=old.copy();new[:4]=sigmoid((margin*reference["heads"]).sum(axis=1))
                    legacy.append(old);boundary.append(new)
    return np.array(X),np.array(Y,float),legacy,boundary

def train():
    x,y,*_=sample(range(60));v,vy,*_=sample(range(100,110))
    mu=x.mean(axis=(0,1));sd=x.std(axis=(0,1)).clip(.01)
    norm=lambda X: patches((X-mu)/sd)
    p=norm(x);vp=norm(v);rng=np.random.default_rng(330)
    k=rng.normal(0,.06,(p.shape[-1],40));b=np.zeros(40);w=rng.normal(0,.06,(200,6));h=np.zeros(6)
    params=[k,b,w,h];mom=[np.zeros_like(q) for q in params];var=[z.copy() for z in mom]
    best=float("inf");step=0
    for epoch in range(65):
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
            best=loss;np.savez(MODEL,k=k,b=b,w=w,h=h,mu=mu,sd=sd,channels=list(CHANNELS),labels=LABELS)
    with np.load(CANDIDATE) as other:t,ty,old,assisted=sample(range(500,516),other)
    with np.load(MODEL) as m:pred=forward(norm(t),*[m[n] for n in ("k","b","w","h")])[0]
    results={}
    for name,scores in [("original",old),("cutoff_assisted",assisted),("signal_cnn",pred)]:
        decisions=np.array(scores)>=.5
        results[name]=dict(exact=int((decisions==ty).all(axis=1).sum()),errors=(decisions!=ty).sum(0).tolist())
    report=dict(training=len(y),validation=len(vy),fresh=len(ty),groups=[60,10,16],labels=LABELS,results=results)
    MODEL.with_suffix(".json").write_text(json.dumps(report,indent=2))
    print(report)
if __name__=="__main__":train()

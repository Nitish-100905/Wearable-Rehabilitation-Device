"""Separate simulated subjects across training, validation and test."""
import json
import argparse
import numpy as np
from acquisition import simulate, LABELS, CHANNELS
from assessment import cycles
from learning import MODEL,window,patches,forward

def dataset(groups):
    X,y=[],[]
    for group in groups:
        rng=np.random.default_rng(group)
        gain=rng.uniform(.88,1.12)
        pace=rng.uniform(.9,1.1)
        for idx,label in enumerate(LABELS):
            for channel,target in (("elbow",70),("index",50),("palm",.8)):
                fs=list(simulate(channel,target*gain,1,2*pace,25,label,group,noise=.008))
                for a,b in cycles(fs,channel,target):
                    X.append(window(fs[a:b+1]))
                    y.append(idx)
    return np.array(X),np.array(y)

def train(filters,epochs):
    rng=np.random.default_rng(241)
    x,y=dataset(range(18))
    vx,vy=dataset(range(18,22))
    tx,ty=dataset(range(22,28))
    mu=x.mean(axis=(0,1))
    sd=np.maximum(x.std(axis=(0,1)),.01)
    p,v,t=[patches((item-mu)/sd) for item in (x,vx,tx)]
    k=rng.normal(0,.08,(p.shape[-1],filters))
    b=np.zeros(filters)
    w=rng.normal(0,.08,(filters*5,6))
    h=np.zeros(6)
    best=float("inf")
    for epoch in range(epochs):
        for ids in np.array_split(rng.permutation(len(y)),12):
            prob,pool,z=forward(p[ids],k,b,w,h)
            grad=(prob-np.eye(6)[y[ids]])/len(ids)
            dz=np.repeat((grad@w.T).reshape(len(ids),5,filters)/6,6,axis=1)*(z>0)
            k-=.04*(p[ids].reshape(-1,k.shape[0]).T@dz.reshape(-1,filters))
            b-=.04*dz.sum(axis=(0,1))
            w-=.04*pool.T@grad
            h-=.04*grad.sum(axis=0)
        prob=forward(v,k,b,w,h)[0]
        loss=-np.log(prob[np.arange(len(vy)),vy].clip(1e-12)).mean()
        if loss<best:
            best=loss
            np.savez(MODEL,k=k,b=b,w=w,h=h,mu=mu,sd=sd,labels=LABELS,channels=list(CHANNELS))
    with np.load(MODEL) as m:
        pred=forward(t,*[m[key] for key in ("k","b","w","h")])[0].argmax(axis=1)
    matrix=np.zeros((6,6),int)
    np.add.at(matrix,(ty,pred),1)
    precision=matrix.diagonal()/matrix.sum(0).clip(1)
    recall=matrix.diagonal()/matrix.sum(1).clip(1)
    report=dict(source="simulated sensor data",subjects=[18,4,6],labels=LABELS,confusion=matrix.tolist(),accuracy=float((pred==ty).mean()),precision=precision.tolist(),recall=recall.tolist(),f1=(2*precision*recall/(precision+recall).clip(1e-10)).tolist())
    MODEL.with_suffix(".json").write_text(json.dumps(report,indent=2))
    print(report)
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--filters",type=int,default=20)
    parser.add_argument("--epochs",type=int,default=60)
    args=parser.parse_args()
    train(args.filters,args.epochs)

"""Weighted DTW and completed-cycle segmentation."""
import math
from statistics import mean, pstdev

def dtw(x,y,weights,scales):
    k = len(weights)
    if not x or not y or not k or len(scales)!=k or min(weights)<0 or sum(weights)<=0 or min(scales)<=0:
        raise ValueError("Invalid trajectory or channel configuration")
    if any(len(row)!=k or not all(map(math.isfinite,row)) for row in [*x,*y]) or not all(map(math.isfinite,[*weights,*scales])):
        raise ValueError("Invalid channel value")
    costs = {(0,0):0.}
    previous = {}
    for i,a in enumerate(x,1):
        for j,b in enumerate(y,1):
            parent = min(((i-1,j-1),(i-1,j),(i,j-1)),key=lambda p:costs.get(p,math.inf))
            costs[i,j] = costs[parent]+sum(w*((u-v)/s)**2 for u,v,w,s in zip(a,b,weights,scales))
            previous[i,j] = parent
    p = len(x),len(y)
    total = costs[p]
    path = []
    while p!=(0,0):
        path.append([p[0]-1,p[1]-1])
        p = previous[p]
    return {"distance":math.sqrt(total/(len(path)*sum(weights))),"path":path[::-1]}

def cycles(frames,channel,target):
    start = None
    high = False
    result = []
    filtered = None
    for i,f in enumerate(frames):
        value = f.samples[channel].calibrated
        if value is None or (i and f.time-frames[i-1].time>.25):
            start,high,filtered = None,False,None
            continue
        filtered = value if filtered is None else .8*value+.2*filtered
        if filtered <= .06*target:
            if high and start is not None: result.append((start,i))
            start,high = i,False
        elif start is not None and filtered>.25*target:
            high = True
    return result

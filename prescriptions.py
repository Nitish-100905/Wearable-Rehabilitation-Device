import math
from arm import DERIVED
from acquisition import CHANNELS
from review import MESSAGES

def configure(rx,options):
    allowed={"channels","reference","weights","scales","range_tol","tempo_tol","dtw_limit","messages"}
    if not isinstance(options,dict) or set(options)-allowed: raise ValueError("Unknown rule setting")
    result={**rx,**options}
    channels=result["channels"]; n=len(channels)
    def positive(v):return type(v) in (float,int) and math.isfinite(v) and v>0
    if not isinstance(channels,list) or not 1<=n<=31 or len(set(channels))!=n or any(c not in CHANNELS and c not in DERIVED for c in channels) or rx["primary"] not in channels:raise ValueError("Invalid required channels")
    if channels!=rx["channels"] and "reference" not in options:raise ValueError("Provide matching reference samples")
    for key in ("weights","scales"):
        if len(result[key])!=n or not all(map(positive,result[key])):raise ValueError("Invalid channel weights or scales")
    ref=result["reference"]
    if not 2<=len(ref)<=512 or any(len(row)!=n or not all(type(v) in (float,int) and math.isfinite(v) for v in row) for row in ref):raise ValueError("Invalid reference trajectory")
    if not all(positive(result[k]) for k in ("range_tol","tempo_tol","dtw_limit")):raise ValueError("Invalid tolerances")
    messages=result["messages"]
    if set(messages)!=set(MESSAGES) or not all(isinstance(v,str) and 0<len(v)<=300 for v in messages.values()):raise ValueError("Specify approved wording for each feedback category")
    return result

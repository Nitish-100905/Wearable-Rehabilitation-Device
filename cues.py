"""Simulation-only coaching reference, frozen when a new session starts."""
import json
from math import isfinite
from statistics import quantiles

TEXT="Your upper body is turning as you bend your arm. Try keeping your chest steady and letting your elbow do the bending."

def reference(db,patient,rxid):
    rows=db.execute("""SELECT id,report,raw FROM sessions WHERE patient=? AND rxid=? AND source='simulation' AND calibration='simulation-linear-v1' AND placement='simulated-standard' AND report IS NOT NULL ORDER BY id""",(patient,rxid))
    ids=[];limits=[]
    for sid,report,raw in rows:
        r=json.loads(report)
        if not r["cycles"] or not all(m["valid"] for m in r["metrics"]):continue
        speeds=[f["samples"]["chest_gyro_y"]["calibrated"] for f in json.loads(raw)]
        if len(speeds)<10 or any(v is None or not isfinite(v) for v in speeds):continue
        ids.append(sid);limits.append(quantiles([abs(v) for v in speeds],n=20)[18])
        if len(ids)==2:return {"sessions":ids,"limit":max(limits)*1.5+2,"text":TEXT}
    return None

MOVEMENT={
    "short":("Short bend","That bend stopped short. Aim for your usual prescribed bend, if comfortable."),
    "far":("Deep bend","That bend went past your target. Try a smaller bend."),
    "fast":("Fast pace","That was quick. Take a little more time on the next bend."),
    "slow":("Slow pace","That bend took longer than planned. Follow the rhythm your clinician set."),
}

def movement_events(frames,bounds,rx,n):
    """Emit each distinct correction once. Pace needs two observed returns."""
    if rx["primary"] in ("palm","rotation","shoulder"):return []
    seen=set()
    events=[]
    previous=None
    for rep,(a,b) in enumerate(bounds,1):
        if b>=n:break
        part=frames[a:b+1]
        readings=[f.samples[rx["primary"]].calibrated for f in part]
        if any(v is None or not isfinite(v) for v in readings):
            previous=None
            continue
        def record(code,observed,target):
            if code in seen:return
            seen.add(code)
            label,text=MOVEMENT[code]
            events.append(dict(code=code,label=label,text=text,rep=rep,time=frames[b].time,observed=observed,target=target))
        span=max(readings)-min(readings)
        if span<rx["target"]*(1-rx["range_tol"]):record("short",span,rx["target"])
        elif span>rx["target"]*(1+rx["range_tol"]):record("far",span,rx["target"])
        if previous is not None:
            interval=frames[previous:b+1]
            if all(f.samples[rx["primary"]].calibrated is not None for f in interval) and all(y.time-x.time<=.25 for x,y in zip(interval,interval[1:])):
                duration=frames[b].time-frames[previous].time
                if duration<rx["tempo"]*(1-rx["tempo_tol"]):record("fast",duration,rx["tempo"])
                elif duration>rx["tempo"]*(1+rx["tempo_tol"]):record("slow",duration,rx["tempo"])
        previous=b
    return events
def encouragement(rx,bounds,n,time_at,value_at):
    """Only acknowledge a measured, on-pace return after the second rep."""
    if len(bounds)<2 or bounds[1][1]>=n:return []
    a,b=bounds[1]
    previous=bounds[0][1]
    dt=time_at(b)-time_at(previous)
    if abs(dt-rx['tempo'])>rx['tempo']*rx['tempo_tol']:return []
    for i in range(previous+1,b+1):
        if not 0<time_at(i)-time_at(i-1)<=.25:return []
    for k,goal in (rx.get('linked_goals') or {rx['primary']:rx['target']}).items():
        values=[value_at(i,k) for i in range(a,b+1)]
        if any(v is None or not isfinite(v) for v in values):return []
        if abs(max(values)-min(values)-goal)>goal*rx['range_tol']:return []
    speeds=[value_at(i,"chest_gyro_y") for i in range(a,b+1)]
    if any(v is None or not isfinite(v) for v in speeds) or sum(map(abs,speeds))/len(speeds)>5:return []
    return [dict(code="steady",label="On target",rep=2,time=time_at(b),text="That movement matched your goal and pace. Keep that rhythm.")]

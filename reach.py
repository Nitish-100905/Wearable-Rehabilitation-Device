"""Simulation-only synchronized reach. Keep the original eleven CNN presets."""
import math
from statistics import mean
from html import escape
import arm
from acquisition import simulate
from assessment import cycles
from whole_arm import predict_arm

TARGETS={"shoulder":36,"elbow":48,"wrist":24,**dict.fromkeys(arm.FINGERS,65)}
TEXT="Your chest is moving with your arm. Try keeping your chest steady as you lift your arm and close your hand."
LIMIT=10
def targets(goal):
    return {k:v*goal/48 for k,v in TARGETS.items()}

def template(reps=4,tempo=2.6,goal=48):
    if not 1<=goal<=60:raise ValueError("Reach target out of range")
    from review import prescription
    rx=prescription("Whole arm · Reach and grasp","elbow",goal,reps,tempo,category="simulation-demo")
    channels=list(TARGETS)+["chest_gyro_y"]
    frames=list(simulate("reach",goal,1,tempo,noise=0))
    a,b=cycles(frames,"elbow",goal)[0]
    rx.update(coordinated=True,channels=channels,weights=[1,1,1,*([.2]*5),1],scales=[*targets(goal).values(),LIMIT],
        reference=[[f.samples[c].calibrated for c in channels] for f in frames[a:b+1]])
    return rx

def event(frames,n):
    streak=0
    for f in frames[:n]:
        v=f.samples["chest_gyro_y"].calibrated
        streak=streak+1 if v is not None and abs(v)>LIMIT else 0
        if streak>=8:
            return [dict(code="reach",label="Chest movement",text=TEXT,time=f.time,rep=1)]
    return []

def evaluate(report,frames,rx):
    rows=[]
    for key,target in targets(rx["target"]).items():
        spans=[];scores=[]
        for a,b in report["cycles"]:
            part=frames[a:b+1]
            values=[f.samples[key].calibrated for f in part]
            if None in values:continue
            spans.append(max(values)-min(values))
            try:scores.append(predict_arm(part,dict(rx,primary=key,target=target)))
            except (FileNotFoundError,ValueError):pass
        if not spans:continue
        avg=mean(spans)
        rows.append(dict(joint=key,target=target,span=avg,rule="Within range" if abs(avg-target)<=target*rx["range_tol"] else "Short" if avg<target else "Far",scores=scores))
    triggered=event(frames,len(frames))
    report["reach"]=dict(rows=rows,chest=bool(triggered),limit=LIMIT)
    report["movement_events"]=sorted(triggered+report["movement_events"],key=lambda e:e["time"])
    if triggered and report["quality"]>=.98:
        report["feedback"]=dict(category="review",reason="Sustained chest motion exceeded the chest movement limit.",text=TEXT)

def panel(r):
    info=r["reach"]
    rows=[]
    for item in info["rows"]:
        scores=item["scores"]
        value=f'{mean(s["compensatory"] for s in scores):.1%}' if scores else "Unavailable"
        rows.append(f'<tr><td>{escape(item["joint"].title())}</td><td>{item["span"]:.1f}° / {item["target"]}°</td><td>{item["rule"]}</td><td>{value}</td></tr>')
    distance=r["distance"]
    trajectory="Unavailable" if distance is None else f'{distance:.3f} / {r["dtw_limit"]:.2f} · '+("Outside" if distance>r["dtw_limit"] else "Within")
    score=r["probabilities"].get("compensatory")
    cnn="Unavailable" if score is None else f'{score:.1%} · '+("Flagged" if score>=.5 else "Below cutoff")
    chest="Flagged" if info["chest"] else "Within limit"
    return f"""<section class="reachReport"><h3>Reach and grasp · {len(r['cycles'])} reps</h3><div class="statGrid">
    <div><span>Chest rule</span><strong>{chest}</strong></div><div><span>CNN · Compensation</span><strong>{cnn}</strong></div><div><span>Combined DTW</span><strong>{trajectory}</strong></div></div>
    <p>Chest speed above {LIMIT}°/s for 8 consecutive samples triggers the chest cue. DTW compares all eight movements and chest speed with a steady-chest reference.</p>
    <table><tr><th>Movement</th><th>Mean span / goal</th><th>Range rule</th><th>CNN compensation</th></tr>{''.join(rows)}</table>
    <p>Experimental · The CNN scores each movement with the same chest signal. The headline and detailed repetition scores use the elbow. These scores share evidence. Training used isolated movements.</p></section>"""

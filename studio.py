"""Time-gated simulated sensor acquisition and shared recording playback."""
import json,time,math
import cues,reach
from functools import lru_cache
from html import escape
from acquisition import simulate,CHANNELS
from assessment import cycles

def migrate(db):
    if "controls" not in {r[1] for r in db.execute("pragma table_info(sessions)")}:
        db.execute("alter table sessions add column controls text default '{}'")

def controls(fields):
    values={}
    for key,low,high,default in (("amplitude",25,150,100),("speed",50,180,100),("compensation",0,100,0)):
        v=float(fields.get(key,default))
        if not low<=v<=high:raise ValueError("Invalid simulation control")
        values[key]=v
    return values

@lru_cache(maxsize=3)
def generated(primary,target,reps,tempo,scenario,seed,settings):
    opts=json.loads(settings or "{}")
    frames=list(simulate(primary,target*opts.get("amplitude",100)/100,reps,tempo*100/opts.get("speed",100),scenario=scenario,seed=seed,compensation=opts.get("compensation",0)/100))
    return frames,cycles(frames,"elbow" if primary=="reach" else primary,target)

def capture(db,row):
    rx=json.loads(db.execute("select body from rx where id=?",(row["rxid"],)).fetchone()[0])
    frames,bounds=generated("reach" if rx.get("coordinated") else rx["primary"],rx["target"],rx["reps"],rx["tempo"],row["scenario"],row["seed"],row["controls"])
    n=max(0,min(len(frames),int((time.time()-row["started"])*25)+1))
    return rx,frames,n,bounds

def packet(db,row,start):
    names=list(CHANNELS)
    if row["report"] is None:
        rx,frames,n,bounds=capture(db,row)
        chunk=[[f.time,*[f.samples[c].calibrated for c in names]] for f in frames[start:n]]
        events=cues.movement_events(frames,bounds,rx,n)
        end=n==len(frames)
    else:
        rx=json.loads(db.execute("select body from rx where id=?",(row["rxid"],)).fetchone()[0])
        raw=json.loads(row["raw"])
        chunk=[[f["time"],*[f["samples"][c]["calibrated"] for c in names]] for f in raw[start:]]
        events=json.loads(row["report"]).get("movement_events",[])
        bounds=json.loads(row["report"])["cycles"];n=len(raw);end=True
    if rx.get("coordinated"):
        for key in ("shoulder","wrist"):
            names.append(key)
            for sample,f in zip(chunk,frames[start:n] if row["report"] is None else raw[start:]):
                sample.append(f.samples[key].calibrated if row["report"] is None else f["samples"][key]["calibrated"])
        if row["report"] is None:events=reach.event(frames,n)+events
    if rx["primary"] not in names:
        names.append(rx["primary"])
        if row["report"] is None:
            for sample,frame in zip(chunk,frames[start:n]):sample.append(frame.samples[rx["primary"]].calibrated)
        else:
            for sample,frame in zip(chunk,raw[start:]):sample.append(frame["samples"][rx["primary"]]["calibrated"])
    if len(bounds)>1 and bounds[1][1]<n:
        second=bounds[1][1]
        second_time=frames[second].time if row["report"] is None else raw[second]["time"]
        if rx.get("coordinated"):rx=dict(rx,linked_goals=reach.targets(rx["target"]))
        if row["report"] is None:
            good=cues.encouragement(rx,bounds,n,lambda i:frames[i].time,lambda i,k:frames[i].samples[k].calibrated)
        else:
            good=cues.encouragement(rx,bounds,n,lambda i:raw[i]["time"],lambda i,k:raw[i]["samples"][k]["calibrated"])
        if not events or events[0]['time']>second_time:events=good+events
    return dict(coordinated=rx.get("coordinated",False),events=events,cue=json.loads(row['controls'] or '{}').get('cue'),samples=chunk,channels=names,unit=CHANNELS.get(rx["primary"],(None,None,"deg"))[2],primary=rx["primary"],target=rx["target"],reps=rx["reps"],cycles=[[a,b] for a,b in bounds if b<n],ends=[b for a,b in bounds if b<n],done=end)

def sliders():
    return "".join(f'<label>{label} <output>{default}%</output><input type="range" name="{key}" min="{low}" max="{high}" value="{default}" oninput="this.previousElementSibling.value=this.value+String.fromCharCode(37)"></label>' for key,label,low,high,default in (("amplitude","Movement amplitude",30,150,100),("speed","Movement speed",50,180,100),("compensation","Supporting movement",0,100,0)))

def panel(sid,live=False,when="",summary="",ready=True):
    sound="" if live else f'<div class="spoken"><b>Listen to your feedback</b><audio controls preload="none" aria-label="Session feedback" data-ready="{int(ready)}" src="/audio/{sid}"></audio><span role="status"></span></div>'
    intro="Follow your prescribed movement. Listen for feedback as you go." if live else summary or "Start replay to hear the movement cues."
    mode="Live progress" if live else "Recording replay"
    return f'<article class="studio" data-session="{sid}" data-live="{int(live)}"><header>{mode} · {when}</header><div class="cueBox"><strong>Movement coach</strong><p role="status">{escape(intro)}</p>{sound}<button type="button" class="say" hidden>Hear cue again</button> <button type="button" class="mute">Mute voice</button><button type="button" class="play" hidden>Replay with cues</button></div><div class="studioGrid"><div><canvas class="arm" width="720" height="440" aria-label="Arm with four IMUs, six flex sensors and palm pressure sensor"></canvas><div class="sensorKey"><span>● IMU</span><span>● Flex sensor</span><span>● Palm FSR</span></div><small>Select a sensor point to view its trace.</small></div><div><label>Sensor trace <select class="channel"></select></label><canvas class="trace" width="520" height="230" aria-label="Sensor value versus time"></canvas></div></div><p class="numbers" aria-live="off">Loading sensor samples…</p></article>'

def evidence(r):
    def val(x):return "Unavailable" if x is None else f"{x:.2f}"
    rows="".join(f'<tr><td>{escape(m["metric"])}</td><td>{val(m["measured"])}</td><td>{val(m["target"])}</td><td>{escape(m["status"])}</td></tr>' for m in r["metrics"])
    bars="".join(f'<label>{escape(k)} <meter min="0" max="1" value="{v}"></meter> {v:.0%}</label>' for k,v in r["probabilities"].items())
    if not bars:bars="No CNN score available for this recording."
    rep_table=""
    if r.get("rep_flags"):
        rows_by_rep=[]
        for item in r["rep_flags"]:
            labels=item["labels"]
            found="Unavailable" if labels is None else ", ".join(f'{escape(k)} ({item["scores"][k]:.1%})' for k in labels) or "No issue flagged"
            rows_by_rep.append(f'<tr><td>{item["rep"]}</td><td>{found}</td></tr>')
        rep_table="<h4>Multi-label CNN findings by repetition</h4><table><tr><th>Rep</th><th>Detected issues and model scores</th></tr>"+"".join(rows_by_rep)+"</table>"
    comparison=""
    if "dtw_limit" in r:
        items=[]
        for metric,low,high in zip(r["metrics"],("short","fast"),("far","slow")):
            if not metric["valid"] or not r["probabilities"]:continue
            rule={low if metric["difference"]<0 else high} if metric["status"]=="outside" else set()
            cnn={k for k in (low,high) if r["probabilities"][k]>=.5}
            scores=", ".join(f'{k} {r["probabilities"][k]:.1%}' for k in (low,high))
            items.append(f'<tr><td>{metric["metric"]}</td><td>{", ".join(sorted(rule)) or "Within tolerance"}</td><td>{scores}</td><td>{"Agree" if cnn==rule else "Disagree"}</td></tr>')
        trajectory="Unavailable" if r["distance"] is None else f'{r["distance"]:.3f} against a review cutoff of {r["dtw_limit"]:.2f} ({"flagged" if r["distance"]>r["dtw_limit"] else "within tolerance"})'
        comparison="<h4>Evidence comparison</h4><table><tr><th>Metric</th><th>Session rule</th><th>Mean CNN scores (flag at 50%)</th><th>Rule vs CNN</th></tr>"+"".join(items)+"</table><p>Overall trajectory (DTW): "+trajectory+". DTW measures alignment across channels and gives no separate short or fast label.</p>"
    model=escape(r.get("model") or "No model recorded")
    if "dtw_limit" in r and not items:
        comparison="<p>CNN comparison unavailable for this recording.</p><p>Overall trajectory (DTW) "+trajectory+"</p>"
    return f'<div class="modelInfo"><strong>{model}</strong> · {len(r.get("predictions",[]))} scored repetitions</div>{comparison}<h4>Assessment</h4><table><tr><th>Metric</th><th>Measured</th><th>Target</th><th>Status</th></tr>{rows}</table><p>Required signals available {r["quality"]:.1%} · Normalized DTW distance {val(r["distance"])}</p><h4>CNN class probabilities</h4><div>{bars}</div>{rep_table}'

def model_change(report):
    pairs=[item for item in report.get("rep_flags",[]) if item.get("old_scores") and item.get("scores")]
    if not pairs:return ""
    from statistics import mean
    cards=[]
    for key,label in (("short","Short bend"),("fast","Fast movement")):
        checkpoints=[("Original CNN","old_scores"),("Cutoff-assisted CNN","scores")]
        if "assisted_scores" in pairs[0]:
            checkpoints=[("Original CNN","old_scores"),("Cutoff-assisted CNN","assisted_scores"),("Sensor + prescription CNN","scores")]
        if "signal_scores" in pairs[0]:
            checkpoints[-1]=("Signal CNN v3","signal_scores")
            checkpoints.append(("Whole-arm CNN v4","scores"))
        bars=[]
        for name,field in checkpoints:
            score=mean(item[field][key] for item in pairs)
            bars.append(f'<p><small>{name}</small> <b>{score:.1%}</b></p><meter min="0" max="1" value="{score}"></meter>')
        decision="Flagged" if score>=.5 else "Below cutoff"
        cards.append(f'<div class="modelCard"><h4>{label}</h4>'+"".join(bars)+f'<strong>{decision}</strong></div>')
    return '<div class="compare"><h3>Checkpoint comparison</h3><p>Mean scores on the same repetitions. A score of 50% triggers a flag.</p><div class="modelGrid">'+"".join(cards)+'</div></div>'

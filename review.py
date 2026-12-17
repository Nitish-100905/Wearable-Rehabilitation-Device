import math
import arm
from statistics import mean,pstdev
from assessment import cycles,dtw
from boundary_model import predict_pair
from signal_model import predict_signal
from whole_arm import predict_arm,VERSION
from acquisition import simulate,CHANNELS

MESSAGES={"quality":"Some readings were unavailable. Ask your clinician to review this recording.","review":"The measurements need review by your clinician.","range":"The recorded movement span differs from your prescribed target.","tempo":"The recorded pace differs from your prescribed tempo.","count":"The recorded repetition count differs from your prescription.","met":"The measured targets were met in this recording."}

def prescription(name="Elbow flexion",primary="elbow",target=70.,reps=4,tempo=2.,instructions="Follow your prescribed movement.",category="flexion"):
    if primary not in arm.PRESETS or not 0<target<=180 or not 1<=reps<=30 or not .7<=tempo<=8:
        raise ValueError("Invalid prescription parameters")
    support={"wrist":"hand_gyro_y","rotation":"forearm_gyro_x","shoulder":"upper_arm_gyro_y","fist":"index"}.get(primary,"forearm_gyro_y")
    channels=[primary,support,"chest_gyro_y"]
    frames=list(simulate(primary,target,1,tempo,25,noise=0))
    a,b=cycles(frames,primary,target)[0]
    return dict(name=name,primary=primary,target=target,reps=reps,tempo=tempo,duration=reps*tempo,instructions=instructions,category=category,channels=channels,weights=[1,.5,.5],scales=[target,60,30],reference=[[f.samples[c].calibrated for c in channels] for f in frames[a:b+1]],messages=MESSAGES,range_tol=.2,tempo_tol=.32,dtw_limit=.4)

def arbitrate(metrics,distance,probs,quality,change,rx):
    failures=[m["metric"] for m in metrics if m["status"]=="outside"]
    flags=[name for name,score in probs.items() if name!="correct" and score>=.5]
    if quality<.98: reason,key="Required channels incomplete","quality"
    elif not probs or distance is None: reason,key="Insufficient comparable evidence","review"
    elif failures: reason,key=f"Measured target deviations: {', '.join(failures)}. CNN flags: {', '.join(flags) or 'none'}",failures[0]
    elif distance>rx["dtw_limit"] or any(probs[k]>=.70 for k in flags): reason,key="Trajectory or classifier disagrees with target measurements","review"
    elif change is not None and abs(change)>rx["target"]*.25: reason,key="Substantial change from comparable personal baseline","review"
    else: reason,key="Completed cycles and trajectory support target measurements","met"
    return {"category":key,"reason":reason,"text":rx["messages"][key]}

def assess(frames,rx,baseline=None):
    p=rx["primary"]
    segments=cycles(frames,p,rx["target"])
    quality=sum(f.samples[c].calibrated is not None for f in frames for c in rx["channels"])/max(1,len(frames)*len(rx["channels"]))
    spans=[]; times=[]; alignments=[]; predictions=[]
    rep_flags=[]
    for rep,(a,b) in enumerate(segments,1):
        fs=frames[a:b+1]
        values=[f.samples[p].calibrated for f in fs]
        spans.append(max(values)-min(values))
        times.append(fs[-1].time-fs[0].time)
        rows=[[f.samples[c].calibrated for c in rx["channels"]] for f in fs]
        if all(None not in row for row in rows): alignments.append(dtw(rows,rx["reference"],rx["weights"],rx["scales"]))
        try:
            scores=predict_arm(fs,rx)
            predictions.append(scores)
            item=dict(rep=rep,labels=[k for k,v in scores.items() if v>=.5],scores=scores)
            rep_flags.append(item)
            if p in ("elbow","index","palm"):
                try:
                    assisted,old=predict_pair(fs,rx)
                    item.update(assisted_scores=assisted,old_scores=old,signal_scores=predict_signal(fs,rx))
                except (FileNotFoundError,ValueError):
                    pass
        except (FileNotFoundError,ValueError):
            rep_flags.append(dict(rep=rep,labels=None,scores=None))
    metrics=[]
    for name,measured,target,tol in (("range",mean(spans) if spans else None,rx["target"],rx["range_tol"]),("tempo",mean(times) if times else None,rx["tempo"],rx["tempo_tol"]),("count",len(segments),rx["reps"],0)):
        diff=None if measured is None else measured-target
        valid=diff is not None and quality>=.98
        status="unavailable" if not valid else "met" if abs(diff)<=tol*target else "outside"
        metrics.append(dict(metric=name,measured=measured,target=target,difference=diff,status=status,valid=valid,source=segments,explanation=f"Compared with prescribed target using {tol:.0%} tolerance"))
    probs={k:mean(x[k] for x in predictions) for k in predictions[0]} if predictions else {}
    distance=mean(d["distance"] for d in alignments) if alignments else None
    change=mean(spans)-baseline if baseline is not None and spans and quality>=.98 else None
    return dict(dtw_limit=rx["dtw_limit"],model=VERSION if predictions else None,rep_flags=rep_flags,metrics=metrics,cycles=segments,quality=quality,consistency_sd=pstdev(spans) if spans else None,dtw=alignments,distance=distance,probabilities=probs,predictions=predictions,baseline=baseline,change=change,feedback=arbitrate(metrics,distance,probs,quality,change,rx))

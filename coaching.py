"""Patient explanations derived from the same recordings as the assessment."""
import json,visits
from html import escape
from statistics import mean

def chest_speed(values):
    samples=list(values)
    if not samples or any(v is None for v in samples):
        return None
    return mean(abs(v) for v in samples)

def coaching(db,row,rx,report,frames):
    m={v["metric"]:v for v in report["metrics"]}
    result={"history":[],"chest_speed":None}
    if not all(v["valid"] for v in m.values()):
        result.update(summary="There were too few reliable readings to describe this movement.",motion="Your clinician can review the recording with you.",comparison="This session cannot be compared reliably.",spoken=report["feedback"]["text"])
        return result
    current=chest_speed(f.samples["chest_gyro_y"].calibrated for f in frames)
    result["chest_speed"]=current
    prior=db.execute("SELECT id,report,raw FROM sessions WHERE patient=? AND rxid=? AND source=? AND calibration=? AND placement=? AND id<? AND report IS NOT NULL ORDER BY id DESC",(row["patient"],row["rxid"],row["source"],row["calibration"],row["placement"],row["id"]))
    for old in prior:
        r=json.loads(old["report"])
        if not all(v["valid"] for v in r["metrics"]):continue
        speed=r.get("coaching",{}).get("chest_speed")
        if speed is None:
            speed=chest_speed(f["samples"]["chest_gyro_y"]["calibrated"] for f in json.loads(old["raw"]))
        result["history"].append(dict(id=old["id"],span=r["metrics"][0]["measured"],count=len(r["cycles"]),chest=speed))
        if len(result["history"])==2:break
    from series_feedback import describe_set
    summary,motion,comparison=describe_set(rx,report,m,result["history"],current)
    comparison=visits.relabel(comparison,visits.labels(db,row["patient"]))
    trend=visits.change(result["history"],m["range"])
    if trend:comparison=trend+" "+comparison
    result["trend"]=trend
    result.update(summary=summary,motion=motion,comparison=comparison)
    from speech_text import speech
    result["spoken"]=speech(dict(report,coaching=result))
    return result

def card(r,names=None):
    c=r.get("coaching")
    if not c:return "<p>"+escape(r["feedback"]["text"])+"</p>"
    return ('<aside class="coach"><h3>Your movement feedback</h3><p>'+escape(c["summary"])+'</p><p>'+escape(r["feedback"]["text"])+'</p>'
            +'<details open><summary>What did my upper body do?</summary><p>'+escape(c["motion"])+'</p><button type="button" class="watchChest">Watch my chest movement</button></details>'
            +'<details open><summary>How does this compare with my earlier sessions?</summary><p>'+escape(visits.relabel(c["comparison"].replace(" This set is also a reference for your current plan.",""),names or {}))+'</p></details></aside>')

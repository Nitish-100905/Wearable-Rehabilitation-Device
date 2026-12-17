"""Chart observations retain their own targets and acquisition context."""
from html import escape
import json,visits

def trends(db,person):
    rows=[]
    names=visits.labels(db,person)
    for sid,rxid,source,cal,placement,body,report in db.execute(
            """SELECT s.id,s.rxid,s.source,s.calibration,s.placement,x.body,s.report
            FROM sessions s JOIN rx x ON x.id=s.rxid WHERE s.patient=? AND
            s.report IS NOT NULL ORDER BY s.id""",(person,)):
        rx=json.loads(body)
        r=json.loads(report)
        if r["quality"]<.98:continue
        m={v["metric"]:v["measured"] if v["valid"] else None for v in r["metrics"]}
        key="reach" if rx.get("coordinated") else rx["primary"]
        def percent(value,target):
            return None if value is None else 100*value/target
        rows.append(dict(id=sid,visit=names[sid],rx=rxid,name=rx["name"],key=key,context=[source,cal,placement],
            goal=rx["target"],span=m["range"],duration=m["tempo"],reps=m["count"],
            rangePct=percent(m["range"],rx["target"]),pacePct=percent(m["tempo"],rx["tempo"]),
            completion=percent(m["count"],rx["reps"]),dtw=r["distance"],sd=r["consistency_sd"],
            chest=r.get("coaching",{}).get("chest_speed")))
    return f'<div class="trendHost" data-rows="{escape(json.dumps(rows,allow_nan=False),quote=True)}"></div>'

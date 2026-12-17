"""Compare observed elbow excursion under matching acquisition and workload."""
import json,statistics,arm
from html import escape
from visits import stamp

def point(report,rx,started):
    metrics={m['metric']:m for m in report['metrics']}
    if report['quality']<.98:return None
    key='reach' if rx.get('coordinated') else rx['primary']
    joints=report.get('reach',{}).get('rows',[])
    if key=='reach' and len(joints)!=8:return None
    if not all(m['valid'] for m in metrics.values()) or metrics['count']['status']!='met':return None
    return dict(key=key,joints={x['joint']:x['span'] for x in joints},visit=stamp(started),span=metrics['range']['measured'],goal=rx['target'],
                pace=metrics['tempo']['measured'],tempo=rx['tempo'],reps=rx['reps'],
                chest=report.get('coaching',{}).get('chest_speed'),
                matched=all(m['status']=='met' for m in metrics.values()),
                compensation=report.get('probabilities',{}).get('compensatory'))

def compare(points):
    first,last=points[0],points[-1]
    changes=[b['span']-a['span'] for a,b in zip(points,points[1:])]
    delta=last['span']-first['span']
    steady=all(p['matched'] and p['chest'] is not None and p['chest']<=5
        and p['compensation'] is not None and p['compensation']<.5 for p in points)
    if min(changes)>2 and steady:
        message="You bent your elbow farther each time while keeping your chest steady and staying within the planned pace."
    elif abs(delta)<=2:
        message="Your elbow moved through about the same range even though the goal changed."
    elif delta>2:
        message="Your elbow moved farther overall. Check the pace and chest movement in each set before comparing them."
    else:message="Your elbow moved through a smaller range overall. Ask your clinician to review the recordings."
    return dict(points=points,delta=delta,message=message,steady=steady)

def progress(points,reference):
    key=points[-1]['key']
    if key=='reach':
        from reach import targets
        goals=targets(reference)
        errors=[[abs(p['joints'][k]-v)/v for k,v in goals.items()] for p in points]
    else:
        errors=[[abs(p['span']-reference)/reference] for p in points]
    score=[100*statistics.mean(e) for e in errors]
    improved=all(all(a-b>.01 for a,b in zip(old,new)) for old,new in zip(errors,errors[1:]))
    # A prior error is a baseline, not a reason to veto a subsequent improvement.
    steady=all(p['matched'] and p['chest'] is not None and p['chest']<=5 and
               p['compensation'] is not None and p['compensation']<.5 for p in points[1:])
    label="whole-arm reach" if key=="reach" else arm.PRESETS[key][0].lower()
    delta=points[-1]['span']-points[0]['span']
    if improved and steady:
        action=("You controlled the movement better by reducing the overshoot." if delta<0 else
                "You pressed closer to your original pressure goal." if key=='palm' else
                "All eight movements came closer to their original goals." if key=='reach' else
                "You moved farther without going past the original goal." if points[-1]['span']<=reference else "You came closer to the original goal.")
        msg=action+" Your pace and chest movement stayed within the checks on the follow-up sets."
    elif improved:msg="Your movement came closer to the original goal. Review the other checks with your clinician."
    elif max(score)-min(score)<=1:msg="Your distance from the original goal stayed about the same."
    else:msg="The recordings do not show consistent improvement toward your original goal."
    return dict(points=points,steady=steady,improved=improved and steady,errors=score,reference=reference,
                label=label,delta=delta,message=msg)

def assess(db,row,rx,report):
    current=point(report,rx,row['started'])
    if not current:return
    points=[current]
    seen={row["rxid"]}
    for plan_id,started,body,record in db.execute("""select s.rxid,s.started,x.body,s.report from sessions s join rx x on s.rxid=x.id
       where s.patient=? and s.source=? and s.placement=? and s.calibration=? and s.id<? and s.report is not null
       order by s.id desc""",(row['patient'],row['source'],row['placement'],row['calibration'],row['id'])):
        if plan_id in seen:continue
        seen.add(plan_id)
        previous=json.loads(body)
        if previous.get('category')=='simulation-demo':continue
        old=point(json.loads(record),previous,started)
        if not old or old['key']!=current['key'] or (old['tempo'],old['reps'])!=(current['tempo'],current['reps']):break
        points.insert(0,old)
        if len(points)==4:break
    if len({p['goal'] for p in points})<2:return
    # Preserve the first prescribed goal for this exercise, independent of staged targets.
    original=next((x for (body,) in db.execute('SELECT body FROM rx WHERE patient=? AND id<=? ORDER BY id',(row['patient'],row['rxid']))
                   if (x:=json.loads(body))['primary']==rx['primary'] and bool(x.get('coordinated'))==bool(rx.get('coordinated')) and x['category']!='simulation-demo'),rx)
    result=progress(points,original["target"])
    report['across_plans']=result
    c=report['coaching']
    c['comparison']=result['message']
    from speech_text import speech
    c['spoken']=speech(report)

def panel(report):
    result=report.get('across_plans')
    if not result:return ''
    rows=result['points']
    key=rows[-1].get("key","elbow")
    unit=" rel." if key=="palm" else "°"
    digits=2 if key=="palm" else 1
    label=escape(result.get("label","Elbow flexion").upper())
    measure="relative pressure" if key=="palm" else "elbow span" if key=="reach" else "movement"
    extra=""
    if "errors" in result:
        ref=result["reference"]
        basis="Mean error across eight movements" if key=="reach" else f"Distance from original goal ({ref:g}{unit})"
        extra=f'<p>{basis} · {result["errors"][0]:.1f}% → {result["errors"][-1]:.1f}%</p>'
    top=max(max(p['goal'],p['span']) for p in rows)*1.12
    x=lambda i:65+490*i/(len(rows)-1)
    y=lambda v:178-145*v/top
    svg='<svg viewBox="0 0 620 234" role="img" aria-label="Measured movement and prescribed goal across visits">'
    for field,color in [('goal','#b4601b'),('span','#00746f')]:
        pts=' '.join(f'{x(i)},{y(p[field])}' for i,p in enumerate(rows))
        dash='stroke-dasharray="7 4"' if field=='goal' else ''
        svg+=f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="3" {dash}/>'
        for i,p in enumerate(rows):
            a,b=x(i),y(p[field])
            offset=-13 if (p['goal']>=p['span'])==(field=='goal') else 24
            svg+=f'<circle cx="{a}" cy="{b}" r="5" fill="{color}"/><text x="{a}" y="{b+offset}" fill="{color}">{p[field]:.{digits}f}{unit}</text>'
            if field=='span':svg+=f'<text x="{a}" y="202">{p["visit"][:6]}</text><text x="{a}" y="222">{p["visit"][-8:]}</text>'
    return f'''<section class="across"><small>{label} · LAST {len(rows)} COMPARABLE PLANS</small>
    <h3>Movement across prescriptions</h3><strong>{result["delta"]:+.{digits}f}{unit} change in {measure}</strong>
    {extra}<p>{result["message"]}</p><div><b>● Measured {measure}</b> <b style="color:#a04a12">┄ Prescribed goal</b></div>
    {svg}</svg><small>{rows[-1]["reps"]} repetitions · {rows[-1]["tempo"]:g} seconds per rep prescribed · Last set per plan · Same sensor setup</small></section>'''

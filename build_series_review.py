from pathlib import Path
from html import escape as e
import sqlite3,json,wave
d=sqlite3.connect('file:sessions.sqlite3?mode=ro',uri=True)
doc=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Three-session review</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eef4f7;color:#173249;font:16px/1.5 "Segoe UI",sans-serif}
header{background:#103346;color:white;padding:28px max(5%,calc((100% - 1150px)/2))}h1,h2,h3,p{margin:0 0 10px}small{color:#97ead9;letter-spacing:.12em;font-weight:700}main,nav{max-width:1190px;margin:auto;padding:18px}nav{display:flex;flex-wrap:wrap;gap:7px;position:sticky;top:0;background:#eef4f7;z-index:1}
nav a{background:white;padding:7px 10px;color:#125666;text-decoration:none;border-radius:7px;font-weight:600}nav a:hover,nav a.active{background:#096861;color:white}
section{scroll-margin-top:135px;border:1px solid #d4e2e8;background:white;border-radius:18px;padding:22px;margin-bottom:24px}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
article,figure{margin:0;padding:14px;background:#f0f7f7;border-radius:12px}figure{background:white;border:1px solid #dae5e8;margin-bottom:12px}
svg,audio{width:100%}audio{height:36px}svg{font-size:13px;fill:#234657}b,summary{color:#076863}summary{cursor:pointer}details{margin:10px 0;font-size:14px}article p{font-size:15px}.muted{color:#476578;font-size:14px}
@media(max-width:820px){.grid{grid-template-columns:1fr}nav{position:static}section{scroll-margin-top:10px}main{padding:9px}section{padding:12px}}
</style><header><small>REHAB MONITOR   /   SIMULATED RECORDINGS</small><h1>Three sessions per patient</h1>
<p>12 patients · 36 sets · 17 December 2026</p>Each chart runs from the first set to the third. The dashed line marks the prescribed goal. Lower DTW means a closer match to the reference. The changes were staged for demonstration.</header><nav>''']
doc.extend(f'<a href="#p{i}">Patient {i}</a>' for i in range(1,13))
doc.append('</nav><main>')
def chart(label,vals,unit,goal=None):
    lo=min(vals+[goal] if goal else vals)
    hi=max(vals+[goal] if goal else vals)
    y=lambda v:103-72*(v-lo)/max(.0001,hi-lo)
    pts=[(44+j*105,y(v)) for j,v in enumerate(vals)]
    svg=f'<figure><b>{label}</b><svg viewBox="0 0 300 136" role="img" aria-label="{label}">'
    if goal:svg+=f'<path d="M8 {y(goal)} H292" stroke="#ba651b" stroke-dasharray="5 4" stroke-width="2"/>'
    svg+='<polyline stroke="#007e76" stroke-width="3" fill="none" points="'+' '.join(f'{x},{v}' for x,v in pts)+'"/>'
    for j,(x,v) in enumerate(pts):
        svg+=f'<circle cx="{x}" cy="{v}" r="5" fill="#008378"/><text text-anchor="middle" x="{x}" y="{v-10}">{vals[j]:.{3 if not unit else 1}f}{unit}</text><text text-anchor="middle" x="{x}" y="128">#{ids[j]}</text>'
    return svg+'</svg></figure>'
total=0
for i in range(1,13):
    records=d.execute('select s.id,s.report,x.body from sessions s join rx x on s.rxid=x.id where s.patient=? and s.id between 17 and 52 order by s.id',(f'Patient {i}',)).fetchall()
    assert len(records)==3
    ids=[x[0] for x in records]
    reports=[json.loads(x[1]) for x in records]
    rx=json.loads(records[0][2])
    assert all(len(r['cycles'])==rx['reps'] and r['quality']==1 for r in reports)
    total+=3*rx['reps']
    spans,pace=[[100*r['metrics'][k]['measured']/r['metrics'][k]['target'] for r in reports] for k in (0,1)]
    dtw=[r['distance'] for r in reports]
    assert dtw[0]>dtw[1]>dtw[2] and abs(spans[0]-100)>abs(spans[1]-100)>abs(spans[2]-100)
    assert all(m['status']=='met' for m in reports[-1]['metrics'])
    print(i,ids, [round(v,1) for v in spans],reports[-1]['feedback']['category'])
    unit=' relative pressure' if i==6 else '°'
    doc.append(f'<section id="p{i}"><h2>Patient {i} · {e(rx["name"])}</h2><p>{rx["reps"]} repetitions · {rx["tempo"]} s per rep · {"Elbow " if i==12 else ""}Target {rx["target"]:g}{unit}</p><div class="grid">')
    doc.extend([chart('Movement vs target' if i!=12 else 'Elbow span vs target',spans,'%',100),chart('Time vs target',pace,'%',100),chart('DTW distance',dtw,'')])
    for j,(sid,r) in enumerate(zip(ids,reports)):
        c=r['coaching']
        with wave.open(f'audio/{sid}.wav') as w:assert w.getnframes()>0
        flags=', '.join(k for k,v in r['probabilities'].items() if v>=.5) or 'No flags'
        doc.append(f'<article><h3>Set {j+1} · Session {sid}</h3><p>{e(c["summary"])}</p><p>{e(c["motion"])}</p><p class="muted">{e(c["comparison"])}</p><details><summary>Assessment details</summary><p>CNN · {flags}</p><p>{e(r["feedback"]["reason"])}</p><p>{e(r["feedback"]["text"])}</p></details><audio controls preload="none" src="audio/{sid}.wav"></audio></article>')
        if i==1:print('cues',[(v['code'],v['time']) for v in r['movement_events']])
    doc.append('</div></section>')
doc.append('''</main><script>onhashchange=()=>document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash===location.hash));onhashchange()</script></html>''')
Path('session-review.html').write_text(''.join(doc),encoding='utf8')
print(total,'reps')


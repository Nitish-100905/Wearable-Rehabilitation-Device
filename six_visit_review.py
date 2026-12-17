from pathlib import Path
import sqlite3,json,visits,wave
from html import escape as e
db=sqlite3.connect('file:sessions.sqlite3?mode=ro',uri=True)
out=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Six-visit review</title><style>
body{margin:0;background:#f0f5f7;color:#173347;font:16px/1.45 "Segoe UI",sans-serif}header{background:#112e41;color:white;padding:25px 5%}header small{color:#93ead5;letter-spacing:2px}main{max-width:1080px;margin:auto;padding:15px}h1,h2,p{margin:6px 0}nav{display:flex;gap:8px;flex-wrap:wrap}nav a{background:white;padding:8px;color:#006961;border-radius:8px;text-decoration:none}section{padding:20px;border-radius:16px;background:white;margin:20px 0}svg{width:100%;min-width:630px;font-size:14px;fill:#405363;text-anchor:middle}.scroll{overflow:auto}details{border-top:1px solid #d1dfe4;padding:12px 0}summary{cursor:pointer;color:#07675e;font-weight:600}audio{height:32px;max-width:100%}.note{background:#fef2db;padding:12px;border-radius:9px}a{color:#03655a}
</style><header><small>SIMULATED MOVEMENT · 17 DECEMBER 2026</small><h1>Improvement and decline</h1><p>12 patients · Six visits each · Local recording times</p><p>The dashed line is the movement goal. The first three visits approach it. The next three move away. Open a visit for timing, CNN flags, DTW and spoken feedback.</p></header><main><nav id="top">''']
out.extend(f'<a href="#p{i}">Patient {i}</a>' for i in range(1,13))
out.append('</nav>')
counts=[0]*6
for i in range(1,13):
 person=f'Patient {i}'
 names=visits.labels(db,person)
 data=[(sid,json.loads(rep)) for sid,rep in db.execute('select id,report from sessions where patient=? and id between 17 and 88 order by id',(person,))]
 assert len(data)==6
 vals=[100*r['metrics'][0]['measured']/r['metrics'][0]['target'] for _,r in data]
 errors=[abs(v-100) for v in vals]
 distances=[r['distance'] for _,r in data]
 sid,r=data[-1]
 assert all(a<b for a,b in zip(errors[2:],errors[3:]))
 counts[0]+=all(a<b for a,b in zip(distances[2:],distances[3:]))
 counts[1]+=bool(r['coaching']['trend'])
 counts[2]+=r['distance']>r['dtw_limit']
 counts[3]+=r['metrics'][0]['status']=='outside'
 counts[4]+=max(r['probabilities'][k] for k in ['short','far'])>=.5
 counts[5]+=sum(len(rec['cycles']) for _,rec in data[3:])
 print(i,[round(x,2) for x in vals[2:]],bool(r['coaching']['trend']))
 when=names[sid][:11]
 out.append(f'<section id="p{i}"><h2>{person} · {e(r["exercise"])}</h2><p>{when} · {"Elbow span" if i==12 else "Movement"} as a percentage of target</p><div class="scroll"><svg viewBox="0 0 820 222" role="img" aria-label="Six recorded visits"><path d="M20 95H800" stroke="#a06219" stroke-dasharray="5 5"/><text x="410" y="18">100% target</text>')
 pts=[(70+136*j,95-(v-100)*1.5) for j,v in enumerate(vals)]
 for seq,color in [(pts[:3],"#00857c"),(pts[2:],"#cc6028")]:
    out.append(f'<polyline fill="none" stroke="{color}" stroke-width="4" points="'+' '.join(f'{x},{y}' for x,y in seq)+'"/>')
 for j,(x,y) in enumerate(pts):
    out.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#134355"/><text x="{x}" y="{y-13}">{vals[j]:.1f}%</text><text x="{x}" y="204">{names[data[j][0]][-8:]}</text>')
 out.append('</svg></div><p class="note">'+e(r['coaching']['trend'] or 'Movement drifted farther from the goal. One step did not exceed the three-percentage-point alert threshold.')+'</p>')
 for sid,r in data:
    with wave.open(f'audio/{sid}.wav') as w:assert w.getnframes()>0
    c=r['coaching']
    flags=', '.join(k for k,v in r['probabilities'].items() if v>=.5) or 'none'
    out.append(f'''<details><summary>{names[sid]} · {e(c["summary"])}</summary><p>{e(c["motion"])}</p><p>{e(visits.relabel(c["comparison"],names))}</p><p>Mean cycle {r["metrics"][1]["measured"]:.2f} s · DTW {r["distance"]:.3f} · CNN flags — {flags}</p><audio controls preload="none" src="audio/{sid}.wav"></audio></details>''')
 out.append('<a href="#top">Back to patients</a></section>')
print('DTW increasing, trend alerts, DTW cutoff, range rule, CNN, reps',counts)
Path('six-visit-review.html').write_text(''.join(out)+'</main></html>',encoding='utf8')

import sqlite3,json,studio,across,visits,wave
from pathlib import Path
from html import escape
d=sqlite3.connect("file:sessions.sqlite3?mode=ro",uri=True);d.row_factory=sqlite3.Row
out=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Exercise progression and hand replay</title><style>
body{margin:0;background:#f0f5f7;color:#173248;font:16px/1.5 Segoe UI,sans-serif}header{background:#102c41;color:white;padding:24px 6%}main{max-width:1040px;margin:auto;padding:18px}section{background:white;border-radius:16px;padding:18px;margin:14px 0}h1,h2,p{margin:6px 0}canvas{width:100%;max-width:810px;display:block;margin:auto;background:#eaf5f3;border-radius:15px}button,a,select{display:inline-block;font:inherit;background:#076860;border:0;color:white;padding:8px 14px;border-radius:8px;cursor:pointer;text-decoration:none;margin:4px 2px}input{width:100%;accent-color:#0b766e}small{letter-spacing:.06em}strong{font-size:22px;color:#075d58}svg{max-width:740px;display:block;margin:auto;font:600 14px Segoe UI,sans-serif;text-anchor:middle}b{color:#00746f}details{background:white;border:1px solid #dbe4e9;border-radius:12px;margin:10px 0;padding:16px}summary{font-weight:650;cursor:pointer}audio{width:min(100%,340px);height:32px}#readout{font-weight:600;padding:8px;text-align:center}header small{color:#a0e3dc}.record{border-top:1px solid #cddae4;padding:14px 0}
#feedback{background:#e6f6f2;border-radius:12px;padding:14px 18px;margin:8px 0}#feedback p{font-size:17px}#feedback label{display:flex;gap:12px;align-items:center;flex-wrap:wrap;font-weight:600}#cue{padding:9px 12px;background:#fff5de;color:#6c3f09;border-radius:8px;margin-top:10px;font-weight:600}#compare{color:#31565c}button:hover{background:#145160}</style><header><small>SIMULATION · 33 RECORDED SETS</small><h1>Movement across prescriptions</h1><p>Each patient’s last set on the original plan is the baseline. The next three sets use revised goals. The same original goal is used to check progress.</p></header>
<main><section><h2>Patient 8 · Index finger</h2><p>The side view estimates how the finger curls from one bend sensor. The separate knuckle angles are illustrative.</p>
<select id="set" aria-label="Recording"><option>37° target</option><option>44° target</option><option selected>50° target</option></select>
<div id="feedback"><strong>Movement coach</strong><p id="summary"></p><p id="compare"></p><label>Listen to your feedback <audio controls id="spoken" preload="none"></audio></label><div id="cue" role="status"></div></div>
<button id="play">Pause</button><button id="slow">Half speed</button><button id="restart">Replay with cues</button><button id="mute">Mute cues</button><button id="repeat" hidden>Hear cue again</button>
<canvas id="arm" width="720" height="440"></canvas><input type="range" min="0" id="seek" aria-label="Recording position"><div id="readout"></div></section>
<h2>Individual results</h2><p>Open any exercise for measured values and audio. Improvement requires a decrease of more than one percentage point in absolute error at every step, with follow-up range, tempo, completion and chest checks. The coordinated exercise checks each of eight signals.</p>''']
clips=[]
total=0
for i in range(2,13):
    rows=d.execute('select * from sessions where patient=? and id>95 order by id',(f'Patient {i}',)).fetchall()
    assert len(rows)==3 and len(set(x['rxid'] for x in rows))==3
    reps=[json.loads(x['report']) for x in rows]
    last=reps[-1]
    result=last['across_plans']
    assert len(result['points'])==4
    print(i,result['improved'],[round(x['span'],2) for x in result['points']],[x['goal'] for x in result['points']], [round(x,1) for x in result['errors']])
    out.append(f'<details><summary>Patient {i} · {escape(last["exercise"])} · Original goal error {result["errors"][0]:.1f}% → {result["errors"][-1]:.1f}%</summary>'+across.panel(last))
    for row,r in zip(rows,reps):
        sid=row['id']
        total+=len(r['cycles'])
        with wave.open(f'audio/{sid}.wav') as w:assert w.getnframes()>0
        out.append(f'<div class="record">{visits.stamp(row["started"])} · {len(r["cycles"])} reps · DTW {r["distance"]:.3f}<p>{escape(r["coaching"]["summary"])}</p><audio controls preload="none" src="audio/{sid}.wav"></audio></div>')
        if i==8:
            m=studio.packet(d,row,0)
            clips.append(dict(id=sid,feedback=r["coaching"]["summary"],comparison=r["coaching"]["comparison"],events=m["events"],t=m["target"],c=m["channels"],s=[[round(v,4) for v in a] for a in m["samples"]]))
    out.append('</details>')
print('Total reps',total)
row=d.execute("select * from sessions where id=83 and patient='Patient 8'").fetchone()
if row:
    m=studio.packet(d,row,0);r=json.loads(row['report'])
    clips.append(dict(id=row['id'],feedback=r['coaching']['summary'],comparison=visits.relabel(r['coaching']['comparison'],visits.labels(d,'Patient 8')),events=m["events"],t=m["target"],c=m["channels"],s=m['samples']))

out.append('<script>'+Path('pose.js').read_text(encoding='utf8')+'\nconst clips='+json.dumps(clips)+'''
const el=id=>document.getElementById(id),seek=el('seek')
let clip,idx=0,playing=false,rate=1,prev=0,muted=false,lastCue=null,said=new Set(),queue=[]
const speech=el('spoken'),voice=new Audio()
if(clips.length>3)el('set').add(new Option('Earlier set · short and fast','earlier'))
let busy=false,sequence=0
function showCue(ev){
 lastCue=ev;el('cue').textContent='Rep '+ev.rep+' · '+ev.text;el('repeat').hidden=false
}
function cancelCue(){
 sequence++;voice.pause();queue=[];busy=false;el('repeat').disabled=false
}
function stop(){cancelCue();speech.pause()}
function resumeVoice(){
 const id=++sequence
 voice.play().catch(()=>{
  if(id!==sequence)return
  busy=false;el('repeat').disabled=false;el('repeat').textContent='Play spoken cue'
 })
}
function next(){
 if(!queue.length||busy||muted)return
 const ev=queue.shift()
 showCue(ev);busy=true;el('repeat').disabled=true
 voice.src='audio/'+ev.code+'-cue.wav';resumeVoice()
}
voice.onended=()=>{busy=false;el('repeat').disabled=false;next()}
function reset(){stop();voice.removeAttribute("src");voice.load();lastCue=null;said.clear();el('repeat').hidden=true;el('cue').textContent='Spoken cues follow your movement. Select Replay with cues to start from the beginning.'}
function load(){reset();clip=clips[el('set').selectedIndex];idx=0;seek.max=clip.s.length-1;el('summary').textContent=clip.feedback;el('compare').textContent=clip.comparison;speech.src='audio/'+clip.id+'.wav';play(true)}
function play(state){playing=state;el('play').textContent=state?'Pause':'Play';if(!state){sequence++;voice.pause()}else{speech.pause();if(busy)resumeVoice();else next()}}
speech.onplay=()=>play(false)
el('set').onchange=load
el('play').onclick=()=>{if(idx>=clip.s.length-1)load();else play(!playing)}
el('restart').onclick=()=>{muted=false;el('mute').textContent='Mute cues';load()}
el('slow').onclick=()=>{rate=rate===1?.5:1;el('slow').textContent=rate===1?'Half speed':'Normal speed'}
el('mute').onclick=()=>{muted=!muted;el('mute').textContent=muted?'Enable spoken cues':'Mute cues';if(muted){if(queue.length)showCue(queue.at(-1));cancelCue()}}
el('repeat').onclick=()=>{if(!lastCue)return;muted=false;el('mute').textContent='Mute cues';speech.pause();queue.unshift(lastCue);next()}
seek.oninput=()=>{reset();idx=+seek.value;play(false);for(const ev of clip.events)if(ev.time<=clip.s[Math.floor(idx)][0]){said.add(ev.code);lastCue=ev;el('cue').textContent=ev.text;el('repeat').hidden=false}}
function tick(now){
 if(playing)idx=Math.min(clip.s.length-1,idx+Math.min(80,now-prev)*rate/40)
 prev=now
 const row=clip.s[Math.floor(idx)],read=c=>row[clip.c.indexOf(c)+1]
 for(const ev of clip.events){
  if(!playing||ev.time>row[0]||said.has(ev.code))continue
  said.add(ev.code)
  if(muted)showCue(ev)
  else{queue.push(ev);next()}
 }
 if(idx>=clip.s.length-1){playing=false;el('play').textContent='Play'}
 pose(el('arm'),read,false,'index','index')
 seek.value=Math.floor(idx)
 el('readout').textContent=row[0].toFixed(2)+' s  ·  Index bend '+read('index').toFixed(1)+'°  ·  Target '+clip.t+'°'
 requestAnimationFrame(tick)
}
load();requestAnimationFrame(tick)
</script></main></html>''')
Path('exercise-progression.html').write_text(''.join(out),encoding='utf8')

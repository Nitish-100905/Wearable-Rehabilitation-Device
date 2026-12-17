import json
from html import escape
import arm,roster

def latest(db,patient):
    row=db.execute("SELECT id,body FROM rx WHERE patient=? AND json_extract(body,'$.category')!='simulation-demo' ORDER BY id DESC LIMIT 1",(patient,)).fetchone()
    return (row[0],json.loads(row[1])) if row else (0,None)

def card(version,rx):
    if not rx:return '<p>No exercise has been assigned.</p>'
    target=f'{rx["target"]:g}'+(' relative pressure' if rx["primary"]=="palm" else '°')
    if rx.get("coordinated"):target=f'Shoulder {rx["target"]*.75:g}° · Elbow {rx["target"]:g}° · Wrist {rx["target"]*.5:g}° · Fingers {rx["target"]*65/48:.1f}°' 
    return f'''<div class="planCard" data-version="{version}"><small>Current prescription · #{version}</small>
    <h3>{escape(rx["name"])}</h3><div class="planFacts"><span>{rx["reps"]} repetitions</span><span>{rx["tempo"]:g} seconds per rep</span><span>Target {target}</span></div>
    <p>{escape(rx["instructions"])}</p></div>'''

def criteria(rx):
    fields=[]
    for key,label,options,base in [
        ("range_tol","Movement tolerance",[.15,.2,.25],.2),
        ("tempo_tol","Pace tolerance",[.25,.32,.37],.32),
        ("dtw_limit","DTW review threshold",[.3,.4,.5],.4)]:
        current=(rx or {}).get(key,base)
        items=""
        for v in sorted(set(options+[current])):
            value=f"{v:.2f}" if key=="dtw_limit" else f"±{v:.0%}"
            items+=f'<option value="{v}" {"selected" if v==current else ""}>{value}{" · Standard" if v==base else ""}</option>'
        fields.append(f'<label>{label}<select name="{key}">{items}</select></label>')
    return '<div class="criteria wide"><b>Assessment preferences</b><p>Smaller tolerances flag smaller differences. DTW checks how closely the movement follows the reference.</p><div>'+"".join(fields)+'</div></div>'

def editor(people,locked=None,rx=None):
    if not people:return '<p>Create a patient account to send a prescription.</p>'
    recipients="".join(f'<option>{escape(p)}</option>' for p in people)
    choices=arm.choices()+'<option value="reach" data-target="48">Whole arm · Reach and grasp</option>'
    if locked:choices=f'<option value="{locked}" data-target="{rx["target"]}">{escape(roster.title(locked))}</option>'
    defaults=escape(json.dumps({k:rx[k] for k in ("reps","tempo","instructions","target")}) if locked else "{}",quote=True)
    return f'''<details id="manage" class="manage"><summary>New prescription</summary>
    <form method="post" action="/prescribe" class="rxForm" data-defaults="{defaults}">
    <label>Send to<select name="patient" required>{recipients}</select></label>
    <label>Exercise<select name="primary">{choices}</select></label>
    <label><span class="targetLabel">Target (degrees)</span><input type="number" name="target" value="70" step="any" min="1" max="180" required></label>
    <label>Repetitions<input type="number" name="reps" min="1" max="30" value="4" required></label>
    <label>Seconds per rep<input name="tempo" type="number" min="0.7" max="8" step="0.1" value="2" required></label>
    <label class="wide">Instructions for the patient<textarea name="instructions" rows="3" required maxlength="1000" placeholder="Describe the starting position, movement and rest breaks."></textarea></label>
    <input type="hidden" name="name" value="Elbow flexion"><input type="hidden" name="category" value="elbow">
    {criteria(rx)}
    <div class="wide preview" aria-live="polite"></div>
    <button>Send prescription</button><span class="rxStatus wide" role="status"></span></form></details>'''

def controls(sliders,scenarios,version,locked=None):
    choices="" if locked else '<label>Exercise<select name="demo"><option value="">Assigned exercise</option><option value="reach">Whole arm · Reach and grasp</option>'+arm.choices()+'</select></label>' 
    return f'''<form method="post" action="/start" class="startPlan"><input name="version" type="hidden" value="{version}">
    <button class="beginPlan">Start prescribed exercise</button>
    <details><summary>Practice options</summary><div class="practice">
    {choices}
    <label>Movement pattern<select name="scenario">{"".join(f'<option>{s}</option>' for s in scenarios)}</select></label>
    {sliders}</div></details></form>'''

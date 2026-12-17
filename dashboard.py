from html import escape
from urllib.parse import quote

def shell(body,role=None):
    clinician=role=="clinician"
    signed=bool(role)
    nav=[("overview","Overview"),("exercise","Patient records" if clinician else "Exercise studio"),("messages","Messages"),("record","Session review"),("progress","Progress charts")]
    if clinician:nav+= [("manage","Prescriptions"),("audit","Audit trail")]
    links="".join(f'<a href="#{key}">{name}</a>' for key,name in nav) if signed else ""
    return ('<div class="appShell"><aside class="rail"><div class="brand"><span class="brandMark" aria-hidden="true">∿</span> Rehab Monitor</div><nav aria-label="Dashboard navigation">'+links+'</nav></aside><main id="overview">'+body+'</main></div>')

def overview(db,people,clinician):
    entries=[r for p in people for r in db.execute("SELECT started,report FROM sessions WHERE patient=? AND report IS NOT NULL",(p,))]
    import json
    reps=sum(len(json.loads(r[1])["cycles"]) for r in entries)
    total_rx=sum(db.execute("SELECT count(*) FROM rx WHERE patient=? AND json_extract(body,'$.category')!='simulation-demo'",(p,)).fetchone()[0] for p in people)
    tiles=[("Patients",len(people)) if clinician else ("Prescription versions",total_rx),("Completed sessions",len(entries)),("Recorded repetitions",reps)]
    return '<div class="statGrid">'+''.join(f'<div><span>{label}</span><b>{v}</b></div>' for label,v in tiles)+'</div>'

"""Loopback research application. Start with python app.py."""
import argparse, getpass, hashlib, hmac, html, json, logging, os, secrets, sqlite3, time
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server
from acquisition import simulate,LABELS
from assessment import cycles
from review import prescription,assess
from prescriptions import configure
from trends import trends
import visits,across
import studio
import dashboard
import arm,reach,plans,roster
import coaching
import cues
from feedback import render,worker

ROOT=Path(__file__).resolve().parent
DB=ROOT/"sessions.sqlite3"
def init(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY,role TEXT,owner TEXT,salt TEXT,hash TEXT);
    CREATE TABLE IF NOT EXISTS tokens(token TEXT PRIMARY KEY,name TEXT,expires REAL);
    CREATE TABLE IF NOT EXISTS rx(id INTEGER PRIMARY KEY,patient TEXT,body TEXT);
    CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY,patient TEXT,rxid INTEGER,started REAL,scenario TEXT,seed INTEGER,raw TEXT,report TEXT,source TEXT,calibration TEXT,placement TEXT);
    CREATE UNIQUE INDEX IF NOT EXISTS active ON sessions(patient) WHERE report IS NULL;
    CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,patient TEXT NOT NULL,sender TEXT NOT NULL,created REAL NOT NULL,body TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS conversation ON messages(patient,id);
    CREATE TABLE IF NOT EXISTS focus(patient TEXT PRIMARY KEY, exercise TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS audit(at REAL,actor TEXT,event TEXT);
    """)
    studio.migrate(db)
def key(password,salt):
    return hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),310000).hex()
def account(db,name,password,role,owner):
    if not name.strip() or len(password)<10: raise ValueError("Enter a name and a password of at least ten characters")
    salt=secrets.token_hex(16)
    db.execute("INSERT INTO users VALUES(?,?,?,?,?)",(name,role,owner,salt,key(password,salt)))
def e(x): return html.escape(str(x),quote=True)
def form(action,body,label):
    return f'<form method="post" action="/{action}">{body}<button>{label}</button></form>'
def field(name,label,value="",kind="text"):
    return f'<label>{label} <input required type="{kind}" name="{name}" value="{e(value)}"></label>'
def page(body,role=None):
    head='<!doctype html><html lang="en"><meta charset=utf-8><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="audio-languages" content="en ta"><title>Rehabilitation monitor</title><link rel="stylesheet" href="/studio.css"><script defer src="/pose.js"></script><script defer src="/studio.js"></script><script defer src="/progress.js"></script>'
    return (head+dashboard.shell(body,role)+'</html>').encode()

def route(db,env):
    path=env["PATH_INFO"].strip("/")
    if path.startswith("ta-") and path[3:] in {code+"-cue.wav" for code in (*cues.MOVEMENT,"chest","reach","steady")}:
        return "200 OK",[("Content-Type","audio/wav")],(ROOT/"audio"/path).read_bytes()
    if path in {code+"-cue.wav" for code in cues.MOVEMENT}:
        return "200 OK",[("Content-Type","audio/wav")],(ROOT/"audio"/path).read_bytes()
    if path in ("chest-cue.wav","reach-cue.wav","steady-cue.wav"):
        return "200 OK",[("Content-Type","audio/wav")],(ROOT/"audio"/path).read_bytes()
    if path in ("studio.js","studio.css","pose.js","progress.js"):
        return "200 OK",[("Content-Type","text/javascript" if path.endswith("js") else "text/css")],(ROOT/path).read_bytes()
    post=env["REQUEST_METHOD"]=="POST"
    if post and env.get("HTTP_ORIGIN") not in (None,"http://"+env.get("HTTP_HOST","")): raise PermissionError()
    size=int(env.get("CONTENT_LENGTH") or 0)
    if size>65536: raise ValueError("Form too large")
    f={k:v[-1] for k,v in parse_qs(env["wsgi.input"].read(size).decode()).items()} if post else {}
    cookie=dict(x.strip().split("=",1) for x in env.get("HTTP_COOKIE","").split(";") if "=" in x).get("session","")
    token=hashlib.sha256(cookie.encode()).hexdigest()
    user=db.execute("SELECT u.* FROM users u JOIN tokens t ON u.name=t.name WHERE token=? AND expires>?",(token,time.time())).fetchone()
    headers=[]
    def redirect(): return "303 See Other",[("Location","/")]+headers,b""
    if path=="login" and post:
        u=db.execute("SELECT * FROM users WHERE name=?",(f["name"],)).fetchone()
        if not u:
            candidate=f["name"].strip().lower()
            if candidate=="clinician" or (candidate.startswith("patient") and candidate[7:].strip().isdigit()):
                normalized="Clinician" if candidate=="clinician" else "Patient "+candidate[7:].strip()
                u=db.execute("SELECT * FROM users WHERE name=?",(normalized,)).fetchone()
        if not u or not hmac.compare_digest(key(f["password"],u["salt"]),u["hash"]): raise PermissionError()
        raw=secrets.token_urlsafe(32)
        db.execute("INSERT INTO tokens VALUES(?,?,?)",(hashlib.sha256(raw.encode()).hexdigest(),u["name"],time.time()+8*3600))
        headers.append(("Set-Cookie","session="+raw+"; HttpOnly; SameSite=Strict; Path=/"))
        return redirect()
    if not user:
        if path: raise PermissionError()
        return "200 OK",[],page('<h2>Sign in to Rehab Monitor</h2>'+form("login",field("name","Username")+field("password","Password",kind="password"),"Sign in"))
    name=user["name"]; clinician=user["role"]=="clinician"
    people=[r[0] for r in db.execute("SELECT name FROM users WHERE owner=? AND role='patient' ORDER BY length(name),name",(name,))] if clinician else [name]
    selected=parse_qs(env.get("QUERY_STRING","")).get("patient",[None])[0]
    visible=[selected] if selected in people else people[:1]
    if path=="updates" and not post:
        state=[]
        for person in visible:
            v,plan=plans.latest(db,person)
            last=db.execute("SELECT max(id) FROM sessions WHERE patient=? AND report IS NOT NULL",(person,)).fetchone()[0] or 0
            count=db.execute("SELECT count(*) FROM rx WHERE patient=? AND json_extract(body,'$.category')!='simulation-demo'",(person,)).fetchone()[0]
            active_id=db.execute("SELECT id FROM sessions WHERE patient=? AND report IS NULL",(person,)).fetchone()
            state.append(dict(active=active_id[0] if active_id else 0,thread=visits.thread(db,person,name),pending=visits.pending(db,people),patient=person,count=count,version=v,card=plans.card(v,plan),last=last))
        return "200 OK",[("Content-Type","application/json")],json.dumps(state).encode()
    if path.startswith("signal/") and not post:
        sid=int(path.split("/")[1])
        row=db.execute("select * from sessions where id=?",(sid,)).fetchone()
        if not row or row["patient"] not in people:raise PermissionError()
        offset=max(0,int(parse_qs(env.get("QUERY_STRING","")).get("from",["0"])[0]))
        return "200 OK",[("Content-Type","application/json")],json.dumps(studio.packet(db,row,offset)).encode()
    if post:
        if path=="logout": db.execute("DELETE FROM tokens WHERE token=?",(token,))
        elif path=="message":
            recipient=f.get("patient")
            if recipient not in people:raise PermissionError()
            message=f.get("body","").strip()
            if not 1<=len(message)<=1500:raise ValueError("Write a message of up to 1500 characters.")
            db.execute("INSERT INTO messages(patient,sender,created,body) VALUES(?,?,?,?)",(recipient,name,time.time(),message))
            return "200 OK",[("Content-Type","application/json")],json.dumps(dict(thread=visits.thread(db,recipient,name),pending=visits.pending(db,people))).encode()
        elif clinician and path=="patient":
            account(db,f["patient"],f["password"],"patient",name)
            db.execute("INSERT INTO rx(patient,body) VALUES(?,?)",(f["patient"],json.dumps(prescription())))
        elif clinician and path=="prescribe" and f["patient"] in people:
            locked=roster.focus(db,f["patient"])
            if locked and locked!=f["primary"]:raise PermissionError()
            if locked:
                f["name"]=roster.title(locked)
                f["category"]=locked
            if f["category"]=="simulation-demo":raise ValueError("Reserved exercise category")
            reps,tempo=int(f["reps"]),float(f["tempo"])
            if not f["instructions"].strip():raise ValueError("Add instructions for the patient.")
            if f["primary"]=="reach":
                rx=reach.template(reps,tempo,float(f.get("target",48)))
                rx.update(category="reach",instructions=f["instructions"])
            else:
                rx=prescription(f["name"],f["primary"],float(f["target"]),reps,tempo,f["instructions"],f["category"])
            opts=json.loads(f.get("options","{}"))
            for setting in ("range_tol","tempo_tol","dtw_limit"):
                if setting in f:
                    value=float(f[setting])
                    if not 0.01<=value<=1:raise ValueError("Invalid assessment setting")
                    opts[setting]=value
            rx=configure(rx,opts)
            db.execute("INSERT INTO rx(patient,body) VALUES(?,?)",(f["patient"],json.dumps(rx)))
        elif not clinician and path=="start" and f["scenario"] in LABELS:
            rxid,assigned=plans.latest(db,name)
            locked=roster.focus(db,name)
            if locked and (f.get("demo") or ("reach" if assigned.get("coordinated") else assigned["primary"])!=locked):raise PermissionError()
            if not f.get("demo") and f.get("version") and int(f["version"])!=rxid:
                return redirect()
            if f.get("demo"):
                movement=f["demo"]
                if movement=="reach":template=reach.template()
                else:
                    title,target=arm.PRESETS[movement]
                    template=prescription(title,movement,target,category="simulation-demo")
                body=json.dumps(template)
                found=db.execute("SELECT id FROM rx WHERE patient=? AND body=?",(name,body)).fetchone()
                rxid=found[0] if found else db.execute("INSERT INTO rx(patient,body) VALUES(?,?)",(name,body)).lastrowid
            settings=studio.controls(f)
            settings['cue']=None if f.get('demo')=='reach' or (not f.get('demo') and assigned.get('coordinated')) else cues.reference(db,name,rxid)
            db.execute("INSERT INTO sessions(patient,rxid,started,scenario,seed,source,calibration,placement,controls) VALUES(?,?,?,?,?,'simulation','simulation-linear-v1','simulated-standard',?)",(name,rxid,time.time(),f["scenario"],secrets.randbits(31),json.dumps(settings)))
        elif not clinician and path=="stop":
            row=db.execute("SELECT * FROM sessions WHERE patient=? AND report IS NULL",(name,)).fetchone()
            if not row: return redirect()
            rx,frames=recording(db,row)
            old=db.execute("SELECT report FROM sessions WHERE patient=? AND rxid=? AND source=? AND calibration=? AND placement=? AND report IS NOT NULL ORDER BY id",(name,row["rxid"],row["source"],row["calibration"],row["placement"]))
            baseline=next((m["measured"] for r in old for m in json.loads(r[0])["metrics"] if m["metric"]=="range" and m["valid"]),None)
            report=assess(frames,rx,baseline)
            report["exercise"]=rx["name"]
            report["movement_events"]=cues.movement_events(frames,report["cycles"],rx,len(frames))
            if rx.get("coordinated"):reach.evaluate(report,frames,rx)
            report["coaching"]=coaching.coaching(db,row,rx,report,frames)
            across.assess(db,row,rx,report)
            db.execute("UPDATE sessions SET raw=?,report=? WHERE id=?",(json.dumps([asdict(i) for i in frames]),json.dumps(report),row["id"]))
            worker.submit(render,report,row["id"])
        else: raise PermissionError()
        db.execute("INSERT INTO audit VALUES(?,?,?)",(time.time(),name,path))
        if path=="prescribe" and env.get("HTTP_ACCEPT")=="application/json":
            version,plan=plans.latest(db,f["patient"])
            return "200 OK",[("Content-Type","application/json")],json.dumps(dict(version=version,card=plans.card(version,plan))).encode()
        return redirect()
    if path=="new-patient":
        if not clinician:raise PermissionError()
        fields=field("patient","New patient username")+field("password","Temporary password",kind="password")
        fields=fields.replace('name="password"','name="password" autocomplete="new-password" minlength="10"')
        return "200 OK",[],page('<a href="/">← Clinician dashboard</a><h2>Create patient account</h2><p>Use at least 10 characters for the temporary password.</p>'+form("patient",fields,"Create patient"))
    if path.startswith(("audio/","report/")):
        sid=int(path.split("/")[1])
        row=db.execute("SELECT * FROM sessions WHERE id=?",(sid,)).fetchone()
        if not row or row["patient"] not in people: raise PermissionError()
        if path.startswith("report/"): return "200 OK",[("Content-Type","application/json")],(row["report"] or "null").encode()
        prefix="ta-" if parse_qs(env.get("QUERY_STRING","")).get("lang")==["ta"] else ""
        return "200 OK",[("Content-Type","audio/wav")],(ROOT/"audio"/f"{prefix}{sid}.wav").read_bytes()
    role="clinician" if clinician else "patient"
    body=f'<div class="accountBar {role}"><div><strong class="roleTitle">{role.title()} dashboard</strong><span>{e(name)}</span></div>'+form("logout","","Sign out")+'</div>'
    body+=dashboard.overview(db,people,clinician)
    if clinician:
        if visible:
            person=visible[0]
            body+=roster.roster(db,people,person)+plans.editor(visible,roster.focus(db,person),plans.latest(db,person)[1])
        else:body+='<a href="/new-patient">＋ Create patient account</a>'
    for ix,person in enumerate(visible):
        names=visits.labels(db,person)
        version,rx=plans.latest(db,person)
        title=f'<h3>{e(person)}</h3><button type="button" class="assign">Prescribe exercise</button>' if clinician else ""
        body+=f'<section class="workspace" data-person="{e(person)}" id="exercise{ix or ""}"><div class="personTitle">{title}</div><div class="planNotice" role="status"></div><div class="currentPlan">{plans.card(version,rx)}</div>'
        body+=visits.panel(db,person,name,clinician)
        active=db.execute("SELECT * FROM sessions WHERE patient=? AND report IS NULL",(person,)).fetchone()
        if active:
            active_rx=json.loads(db.execute("SELECT body FROM rx WHERE id=?",(active["rxid"],)).fetchone()[0])
            body+=f'<h3>{e(active_rx["name"])} · In progress</h3>'+studio.panel(active["id"],True,names[active["id"]])
            if not clinician: body+=form("stop","","Stop and assess")
        elif not clinician: body+=plans.controls(studio.sliders(),LABELS,version,roster.focus(db,person))
        body+=f'<div class="reviewTitle" id="record{ix or ""}"><h3>Session review</h3></div>'
        first=True
        for row in db.execute("SELECT s.id,s.started,s.report,x.body,s.source FROM sessions s JOIN rx x ON x.id=s.rxid WHERE s.patient=? AND s.report IS NOT NULL ORDER BY s.id DESC",(person,)):
            r=json.loads(row["report"]); sid=row["id"]; m=r["metrics"][0]
            body+=f'<details class="sessionRecord" data-sid="{sid}" data-visit="{names[sid]}" data-name="{e(json.loads(row["body"])["name"])}" {"open" if first and not active else ""}><summary>{names[sid]} · {len(r["cycles"])} reps · {e(json.loads(row["body"])["name"])}</summary>{coaching.card(r,names)}<p>Range versus target <meter min="0" max="{m["target"]}" value="{m["measured"] or 0}"></meter> {format(m["measured"],".2f") if m["measured"] is not None else "Unavailable"}</p><p>Baseline comparison · {format(r["change"],"+.2f") if r["change"] is not None else "First comparable session"}</p>'
            first=False
            body+=studio.panel(sid,False,names[sid],r.get("coaching",{}).get("summary",""),(ROOT/"audio"/f"{sid}.wav").exists())+across.panel(r)+(reach.panel(r) if clinician and "reach" in r else studio.model_change(r) if clinician else "")+f'<details class="origin"><summary>Recording details</summary>Source · {e(row["source"])}</details>' 

            if clinician: body+=f'<p>{e(r["feedback"]["reason"].replace("simulation limit","chest movement limit"))}</p>{studio.evidence(r)}<a href="/report/{sid}">Full assessment JSON</a>'
            body+="</details>"
        body+=f'<div class="progressArea" id="progress{ix or ""}">'+trends(db,person)+"</div></section>"
    if clinician:
        body+='<details id="audit"><summary>Audit log' + "</summary>"+"".join(f'<p>{e(row[1])} · {e(row[2])}</p>' for row in db.execute("SELECT * FROM audit ORDER BY at DESC") if row[1] in [name,*visible])+"</details>"
    return "200 OK",[],page(body,role)

def recording(db,row):
    rx,frames,n,_=studio.capture(db,row)
    return rx,frames[:n]

def application(env,start):
    try:
        with closing(sqlite3.connect(DB)) as db,db:
            db.row_factory=sqlite3.Row
            status,headers,data=route(db,env)
    except PermissionError:status,headers,data="403 Forbidden",[],page("Access denied.")
    except (ValueError,KeyError,sqlite3.IntegrityError,FileNotFoundError) as exc:status,headers,data="400 Bad Request",[],page(e(str(exc)))
    if not any(k=="Content-Type" for k,v in headers):headers.append(("Content-Type","text/html; charset=utf-8"))
    start(status,headers+[("Cache-Control","no-store")]);return [data]

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--create-clinician")
    parser.add_argument("--port",type=int,default=8765)
    args=parser.parse_args()
    with closing(sqlite3.connect(DB)) as db,db:
        init(db)
        if args.create_clinician:account(db,args.create_clinician,getpass.getpass("Clinician password: "),"clinician",None)
    if not args.create_clinician:
        print(f"Simulation application at http://127.0.0.1:{args.port}",flush=True)
        from wsgiref.simple_server import WSGIServer
    class DashboardServer(WSGIServer):
        request_queue_size=64
    with make_server("127.0.0.1",args.port,application,server_class=DashboardServer) as server:server.serve_forever()

"""Authenticated practice progression. Reuse completed stages if restarted."""
import os,json,time,sqlite3,urllib.request as web,urllib.parse,http.cookiejar as cookies
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import app,plans,progression
lines=(Path(os.environ['LOCALAPPDATA'])/'RehabMonitor'/'patient-access.txt').read_text(encoding='utf8').splitlines()
def login(name,password):
    client=web.build_opener(web.HTTPCookieProcessor(cookies.CookieJar()))
    def send(path,**fields):
        data=urllib.parse.urlencode(fields).encode() if fields else None
        with client.open('http://127.0.0.1:8765/'+path,data,timeout=90) as response:return response.read()
    send('login',name=name,password=password)
    return send

def run(i):
    name=f'Patient {i}'
    patient=login(name,lines[i].split('|')[-1].strip() if i<12 else os.environ['PREVIOUS_PASSWORD'])
    clinician=login('Clinician',os.environ['CLINICIAN_PASSWORD'])
    db=sqlite3.connect('file:sessions.sqlite3?mode=ro',uri=True)
    rx,old=progression.baseline(db,i)
    baseline=old['metrics'][0]['measured']
    plan=progression.stages(rx,baseline)
    for j,(goal,amp) in enumerate(plan):
        previous=db.execute('select id,report from sessions where patient=? and id>95 order by id',(name,)).fetchall()
        if len(previous)>j and previous[j][1]:continue
        cue="Focus on stopping at the goal without going past it." if baseline>rx['target'] else "Work toward the new target at a steady pace."
        note=rx['instructions']+' '+cue
        version,current=plans.latest(db,name)
        if current['target']!=goal:
            clinician('prescribe',patient=name,primary='reach' if i==12 else rx['primary'],name=rx['name'],category=rx['category'],target=goal,reps=rx['reps'],tempo=rx['tempo'],instructions=note)
        version,current=plans.latest(db,name)
        assert current['target']==goal
        if len(previous)==j:
            patient('start',version=version,scenario='correct',speed=92,amplitude=amp,compensation=0)
        sid,started=db.execute("select id,started from sessions where patient=? and rxid=? and report is null",(name,version)).fetchone()
        time.sleep(max(0,rx['tempo']*rx['reps']/.92+.35-(time.time()-started)))
        assert json.loads(patient(f'signal/{sid}?from=0'))['done']
        patient('stop',submit=1)
        result=json.loads(clinician(f'report/{sid}'))
        info=result['across_plans']
        print(name,j+1,sid,goal,result['metrics'][0]['measured'],info['improved'],flush=True)
        if not info['improved']:raise ValueError(f'{name} review before continuing')
    clinician('logout',submit=1);patient('logout',submit=1);db.close()
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=10) as pool:list(pool.map(run,[2,3,4,5,6,7,9,10,11,12]))

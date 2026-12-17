"""Run the three sets for Patients 1–12 through the authenticated simulator."""
from pathlib import Path
import os,sqlite3,time,json,urllib.request as web,urllib.parse,http.cookiejar as cookies
from concurrent.futures import ThreadPoolExecutor
from series_profiles import settings as previous
def settings(i,j):
    mild=[(92,106,0),(92,96,20),(112,82,0),(114,102,0),(91,83,0),(89,104,0),(111,81,0),(92,105,10),(113,98,12),(91,83,8),(90,100,0),(93,98,19)]
    if j==0:return dict(zip(("amplitude","speed","compensation"),mild[i-1]))
    return previous(i,2-j)
import app,plans
lines=(Path(os.environ['LOCALAPPDATA'])/'RehabMonitor'/'patient-access.txt').read_text(encoding='utf8').splitlines()
def run(i):
    client=web.build_opener(web.HTTPCookieProcessor(cookies.CookieJar()))
    def request(path,**fields):
        body=urllib.parse.urlencode(fields).encode() if fields else None
        with client.open('http://127.0.0.1:8765/'+path,body,timeout=60) as r:return r.read()
    name=f'Patient {i}'
    request('login',name=name,password=lines[i].split('|')[-1].strip() if i<12 else os.environ['PREVIOUS_PASSWORD'])
    db=sqlite3.connect('file:sessions.sqlite3?mode=ro',uri=True)
    version,rx=plans.latest(db,name)
    for j in range(3):
        rows=db.execute("select id,report,controls from sessions where patient=? and id>52 order by id",(name,)).fetchall()
        controls=settings(i,j)
        if len(rows)>j:
            sid,report,cfg=rows[j]
            assert all(json.loads(cfg)[k]==v for k,v in controls.items())
            if report:continue
        else:
            request('start',version=version,scenario='correct',**controls)
            sid=db.execute('select id from sessions where patient=? and report is null',(name,)).fetchone()[0]
        duration=rx['reps']*rx['tempo']*100/controls['speed']
        time.sleep(max(0,duration+.3-(time.time()-db.execute('select started from sessions where id=?',(sid,)).fetchone()[0])))
        assert json.loads(request(f'signal/{sid}?from=0'))['done']
        request('stop',submit=1)
        result=json.loads(request(f'report/{sid}'))
        print(i,j+1,sid,len(result['cycles']),result['coaching']['summary'],flush=True)
    request('logout',submit=1)
    db.close()
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=12) as workers:list(workers.map(run,range(1,13)))


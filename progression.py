import json,sqlite3,app,plans,review,reach,studio,across
def stages(rx,span):
    goal=rx['target']
    if span>goal:
        return [(round(goal*factor,1),amp) for factor,amp in [(.94,123),(.97,113),(1,104)]]
    return [(round(span+(goal-span)*factor,2 if rx["primary"]=="palm" else 0),amp) for factor,amp in [(.34,101),(.68,102),(1,103)]]
def baseline(db,i):
    p=f'Patient {i}'
    body,r=db.execute('select x.body,s.report from sessions s join rx x on s.rxid=x.id where s.patient=? and s.id<=95 order by s.id desc limit 1',(p,)).fetchone()
    return json.loads(body),json.loads(r)
if __name__=='__main__':
 db=sqlite3.connect(app.DB)
 for i in range(2,13):
    rx,r=baseline(db,i)
    points=[across.point(r,rx,0)]
    plan=stages(rx,points[0]['span'])
    for goal,amp in plan:
        x=reach.template(rx['reps'],rx['tempo'],goal) if i==12 else review.prescription(rx['name'],rx['primary'],goal,rx['reps'],rx['tempo'])
        fs,b=studio.generated('reach' if i==12 else x['primary'],goal,x['reps'],x['tempo'],'correct',53,json.dumps(dict(amplitude=amp,speed=92)))
        rep=review.assess(fs,x)
        if i==12:
            rep['movement_events']=[]
            reach.evaluate(rep,fs,x)
        rep['coaching']={'chest_speed':0}
        points.append(across.point(rep,x,0))
    result=across.progress(points,rx['target'])
    print(i,plan,[round(v,2) for v in result['errors']],result['improved'])

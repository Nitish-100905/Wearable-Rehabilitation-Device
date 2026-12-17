"""Three simulator settings per exercise. Values are amplitude, speed and chest movement percentages."""
profiles=[
 [(60,155,0),(77,120,0),(104,92,0)],
 [(58,96,90),(79,94,46),(104,91,0)],
 [(132,58,0),(116,69,0),(104,92,0)],
 [(139,143,0),(128,113,0),(104,92,0)],
 [(61,56,0),(79,69,0),(104,92,0)],
 [(54,145,0),(75,115,0),(104,93,0)],
 [(135,56,0),(118,70,0),(104,92,0)],
 [(64,150,67),(81,114,24),(104,92,0)],
 [(138,119,65),(126,105,30),(104,89,0)],
 [(63,57,58),(78,71,20),(104,92,0)],
 [(58,147,0),(76,108,0),(104,92,0)],
 [(65,126,96),(83,109,52),(104,92,0)]
]
def settings(i,j):
    return dict(zip(('amplitude','speed','compensation'),profiles[i-1][j]))
if __name__=='__main__':
    import sqlite3,plans,studio,review,json,app
    db=sqlite3.connect(app.DB)
    for i in range(1,13):
        _,rx=plans.latest(db,f'Patient {i}')
        stats=[]
        for j in range(3):
            fs,segments=studio.generated('reach' if i==12 else rx['primary'],rx['target'],rx['reps'],rx['tempo'],'correct',22,json.dumps(settings(i,j)))
            r=review.assess(fs,rx)
            stats.append((len(segments),*[round(m['measured']/m['target']*100) if m['measured'] else 0 for m in r['metrics'][:2]],round(r['distance'] or 0,3)))
        print(i,rx['reps'],stats)

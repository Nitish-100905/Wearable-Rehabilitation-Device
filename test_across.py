import unittest,across
class AcrossPlans(unittest.TestCase):
    def test_target_change_alone(self):
        def obs(span,goal,chest=1):
            return dict(span=span,goal=goal,matched=True,chest=chest,compensation=.01)
        base=obs(34,35)
        self.assertIn("same range",across.compare([base,obs(34,45)])["message"])
        self.assertIn("farther each time",across.compare([base,obs(43,45),obs(53,55)])["message"])
        self.assertFalse(across.compare([base,obs(43,45,12)])["steady"])
        self.assertIn("smaller",across.compare([base,obs(24,30)])["message"])
    def test_reference_and_direction(self):
        def p(span,goal):
            return dict(key="wrist",span=span,goal=goal,matched=True,chest=0,compensation=0)
        self.assertFalse(across.progress([p(35,30),p(35,40)],45)["improved"])
        self.assertTrue(across.progress([p(61,45),p(50,43),p(45,45)],45)["improved"])
        self.assertFalse(across.progress([p(45,45),p(55,55)],45)["improved"])
        self.assertTrue(across.progress([p(25,30),p(35,40)],45)["improved"])
    def test_latest_per_prescription(self):
        import sqlite3,json
        db=sqlite3.connect(':memory:')
        db.executescript("create table sessions(id,rxid,patient,source,placement,calibration,started,report);create table rx(id,patient,body);")
        def report(v):
            return dict(quality=1,metrics=[dict(metric=k,measured=x,valid=True,status='met') for k,x in [('range',v),('tempo',2),('count',4)]],probabilities={'compensatory':0},coaching=dict(summary='',motion='',chest_speed=0))
        rx=dict(primary='index',category='index',target=50,tempo=2,reps=4)
        db.execute('insert into rx values(1,1,?)',(json.dumps(rx),))
        for sid,v in enumerate([45,35,25],1):
            db.execute('insert into sessions values(?,1,1,1,1,1,0,?)',(sid,json.dumps(report(v))))
        r=report(33)
        across.assess(db,dict(rxid=2,started=1,patient=1,source=1,placement=1,calibration=1,id=4),dict(rx,target=34),r)
        self.assertEqual([p['span'] for p in r['across_plans']['points']],[25,33])
        db.close()

import unittest
import reach,review,studio,json,sqlite3,time

class ReachTest(unittest.TestCase):
    def test_paired(self):
        rx=reach.template()
        for scenario,flag in [('correct',False),('compensatory',True)]:
            fs=list(reach.simulate('reach',48,4,2.6,scenario=scenario))
            r=review.assess(fs,rx)
            r['movement_events']=[]
            reach.evaluate(r,fs,rx)
            self.assertEqual(len(r['cycles']),4)
            self.assertEqual(len(r['reach']['rows']),8)
            self.assertEqual(r['reach']['chest'],flag)
            self.assertEqual(r['distance']>rx['dtw_limit'],flag)
            self.assertEqual(r['probabilities']['compensatory']>.5,flag)
            self.assertFalse(reach.event(fs,7))
            self.assertIn("Combined DTW",reach.panel(r))
    def test_stream(self):
        with sqlite3.connect(":memory:") as db:
            db.execute("create table rx(id,body)")
            db.execute("insert into rx values(1,?)",(json.dumps(reach.template()),))
            row=dict(rxid=1,scenario="compensatory",seed=17,started=time.time()-13,controls="{}",report=None)
            packet=studio.packet(db,row,0)
            self.assertEqual(len(packet["ends"]),4)
            self.assertEqual(packet["events"][0]["code"],"reach")
            self.assertEqual(len(packet["samples"][0]),len(packet["channels"])+1)

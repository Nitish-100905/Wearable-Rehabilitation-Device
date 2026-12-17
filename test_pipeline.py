import unittest
from acquisition import simulate, CHANNELS, LABELS
from assessment import cycles,dtw

class Pipeline(unittest.TestCase):
    def test_scenarios(self):
        for label in LABELS:
            frames=list(simulate(scenario=label))
            self.assertEqual(len(frames[0].samples),31)
            self.assertEqual(len(cycles(frames,"elbow",70)),4,label)
    def test_faults(self):
        for option in ("missing","invalid"):
            frames=list(simulate(**{option:1}))
            self.assertEqual(cycles(frames,"elbow",70),[])
            self.assertTrue(all(r.calibrated is None for r in frames[0].samples.values()))
    def test_alignment(self):
        x=[[0,1],[1,2]]
        self.assertEqual(dtw(x,x,[1,2],[1,3])["distance"],0)
        self.assertEqual(dtw(x,[x[0],*x],[1,2],[1,3])["distance"],0)
        self.assertGreater(dtw(x,[[3,4]],[1,2],[1,3])["distance"],0)
        with self.assertRaises(ValueError): dtw([],x,[1,2],[1,3])

import unittest
from acquisition import simulate
from assessment import cycles
from review import prescription
from cues import movement_events

class MeasuredCues(unittest.TestCase):
    def test_directions_and_timing(self):
        rx=prescription()
        for amp,period,expected in [(42,1.2,["short","fast"]),(100,3.2,["far","slow"]),(70,2,[])]:
            frames=list(simulate(target=amp,tempo=period))
            bounds=cycles(frames,"elbow",70)
            evaluate=lambda n:movement_events(frames,bounds,rx,n)
            events=evaluate(len(frames))
            self.assertEqual([e["code"] for e in events],expected)
            self.assertEqual(evaluate(bounds[0][1]),[])
            if expected:self.assertEqual([e["rep"] for e in events],[1,2])

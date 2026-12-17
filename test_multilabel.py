import unittest
from acquisition import simulate
from review import assess,prescription

class CombinedMovement(unittest.TestCase):
    def test_multiple_labels_in_same_repetition(self):
        r=assess(list(simulate(target=42,scenario="fast",seed=334)),prescription())
        self.assertEqual(len(r["rep_flags"]),4)
        for i,rep in enumerate(r["rep_flags"],1):
            self.assertEqual(rep["rep"],i)
            self.assertEqual(set(rep["labels"]),{"short","fast"})

import unittest,visits
class TrendChecks(unittest.TestCase):
    def test_directions(self):
        def flag(a,b,c):
            return visits.change([dict(span=b),dict(span=a)],dict(target=100,measured=c))
        self.assertIn('farther',flag(99,80,60))
        self.assertIn('farther',flag(100,115,128))
        self.assertIn('closer',flag(58,74,100))
        self.assertEqual(flag(101,102,103),'')
        self.assertEqual(flag(90,100,88),'')

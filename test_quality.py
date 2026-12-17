import unittest
from acquisition import simulate,esp32_frames
from calibration import calibrate
from prescriptions import configure
from review import assess,prescription

class Quality(unittest.TestCase):
    def test_calibration(self):
        self.assertEqual(calibrate(700,400,1400,0,100),30)
        with self.assertRaises(ValueError):calibrate(400,400,400,0,100)
    def test_adapter(self):
        with self.assertRaises(ValueError):list(esp32_frames([next(simulate())],lambda f:f))
    def test_noise_and_faults(self):
        rx=prescription()
        for params in (dict(invalid=.25),dict(missing=.4)):
            r=assess(list(simulate(**params)),rx)
            self.assertEqual(r["feedback"]["category"],"quality")
        r=assess(list(simulate(noise=.02,drift=.001)),rx)
        self.assertEqual(len(r["cycles"]),4)
    def test_reference(self):
        rx=prescription()
        with self.assertRaises(ValueError):configure(rx,{"weights":[0]})
        self.assertEqual(configure(rx,{"tempo_tol":.1})["tempo_tol"],.1)

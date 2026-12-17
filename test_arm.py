import unittest
import arm
from acquisition import CHANNELS,simulate
from review import prescription,assess

class ArmSimulation(unittest.TestCase):
    def test_presets(self):
        for key,(title,target) in arm.PRESETS.items():
            with self.subTest(key=key):
                rx=prescription(title,key,target)
                frames=list(simulate(key,target))
                self.assertTrue(set(CHANNELS)<=set(frames[0].samples))
                report=assess(frames,rx)
                self.assertEqual(len(report["cycles"]),4)
                self.assertEqual(report["metrics"][0]["status"],"met")
                self.assertLess(report["distance"],rx["dtw_limit"])
                self.assertEqual(report["model"],"whole-arm-v4")
                self.assertEqual(len(report["predictions"]),4)
                self.assertTrue(all(not x["labels"] for x in report["rep_flags"]))
                fast=assess(list(simulate(key,target*.60,scenario="fast",seed=334)),rx)
                self.assertEqual(len(fast["rep_flags"]),4)
                for x in fast["rep_flags"]:
                    self.assertEqual(set(x["labels"]),{"fast","short"})
    def test_missing_imu(self):
        for key in arm.DERIVED:
            self.assertIsNone(next(simulate(key,missing=1)).samples[key].calibrated)

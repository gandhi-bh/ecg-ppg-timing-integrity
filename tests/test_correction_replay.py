import unittest
import numpy as np
from experiments.correction_replay import evaluate, methods, replay


class ReplayTests(unittest.TestCase):
    def test_exact_anchor_control_preserves_trend(self):
        t = (0., 20., 40., 60.)
        y = (200., 221., 242., 263.)
        result = methods(t, y, 60, 60, 700, noise=0)
        np.testing.assert_allclose(result["anchors"], [200,201,202,203])
        np.testing.assert_allclose(result["selective"], result["anchors"])
        np.testing.assert_allclose(result["detrend"], [200]*4)

    def test_no_error_can_be_harmed_by_noisy_references(self):
        y = (200., 210., 220.)
        result = methods((0., 30., 60.), y, 60, 0, 700)
        self.assertEqual(result["unchanged"], y)
        self.assertFalse(np.allclose(result["anchors"], y))
        self.assertNotEqual(result["detrend"], y)

    def test_nonmonotone_warp_rejected(self):
        with self.assertRaises(ValueError):
            replay(np.zeros(501), [100], 500, -1000)

    def test_redetection_controls_and_failure_accounting(self):
        t = np.arange(5000)/500
        peaks = [250,750,1250,1750,2250,2750,3250,3750,4250]
        x = np.zeros_like(t)
        for i in peaks[:-1]:
            u = t-i/500
            x -= 50*(np.tanh((u-.2)/.025)-np.tanh((u-.4)/.025))
        rows = evaluate("fixture", x, peaks, 500, seeds=(700,701))
        self.assertEqual(len(rows), 30)
        self.assertEqual(len({r["supported"] for r in rows}), 1)
        for r in rows:
            self.assertEqual(r["missing"]+r["paired"], r["supported"])
            self.assertLessEqual(r["within_5ms"], r["paired"])
            if r["ramp_ms"] == 0 and r["method"] == "unchanged":
                self.assertGreater(r["missing"], 0)
                self.assertEqual(r["mae_ms"], 0)
            if r["ramp_ms"] and r["method"] == "oracle":
                self.assertLess(r["mae_ms"], 2)

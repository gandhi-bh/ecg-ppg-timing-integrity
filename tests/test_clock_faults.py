import unittest
import numpy as np
from experiments.clock_faults import estimates, study


class FaultTests(unittest.TestCase):
    def test_single_bad_check(self):
        t = np.arange(9.)
        y = 2*t+4
        bad = y.copy()
        bad[3] += 50
        fits = estimates(t, t, bad)
        np.testing.assert_allclose(fits["median_line"], y)
        self.assertEqual(fits["local"][3]-y[3], 50)
        self.assertGreater(abs(fits["least_squares"][3]-y[3]), 1)

    def test_curve_is_not_affine(self):
        x = np.arange(8.)
        fits = estimates(x, x, x*x)
        np.testing.assert_allclose(fits["local"], x*x)
        self.assertGreater(np.max(abs(fits["median_line"]-x*x)), 1)

    def test_invalid_clock_inputs(self):
        for knots in ([0,0,3], [0,1,2], [0,1,np.nan]):
            with self.assertRaises(ValueError):
                estimates([0,3], knots, [1,2,3])

    def test_no_pulses_are_not_zero_error(self):
        rows = study("flat", np.zeros(65000), [1000,3000], 500, [800])
        self.assertTrue(all(r["mae_ms"] is None and r["yield_pct"] == 0 for r in rows))

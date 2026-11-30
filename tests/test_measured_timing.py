import unittest
import numpy as np
from experiments.measured_timing import evaluate, error_profile, experiment

class MeasuredTimingTests(unittest.TestCase):
    def test_no_error_preserves_baseline_except_detrending(self):
        rows={r['method']:r for r in evaluate([0,1,2],[200,210,220],'none',1,0,1)}
        self.assertEqual(rows['no_correction']['baseline_mae_ms'],0)
        self.assertEqual(rows['selective_k2']['baseline_mae_ms'],0)
        self.assertAlmostEqual(rows['slope_removal']['baseline_mae_ms'],10)

    def test_exact_affine_anchors_and_oracle(self):
        for profile in ('offset','linear'):
            rows={r['method']:r for r in evaluate([0,1,2],[200,203,199],profile,2,0,1)}
            self.assertAlmostEqual(rows['simulated_anchors']['baseline_mae_ms'],0)
            self.assertAlmostEqual(rows['oracle_injected_error']['baseline_mae_ms'],0)

    def test_oscillation_aliasing_negative_control(self):
        rows={r['method']:r for r in evaluate([0,45,90,135,180],[200]*5,'oscillating',180,0,1)}
        self.assertGreater(rows['simulated_anchors']['baseline_mae_ms'],7)
        self.assertAlmostEqual(rows['oracle_injected_error']['baseline_mae_ms'],0)

    def test_seed_reproducibility_and_noise_effect(self):
        args=([0,1,2],[200,210,220],'linear',1,5)
        self.assertEqual(evaluate(*args,400),evaluate(*args,400))
        self.assertNotEqual(evaluate(*args,400),evaluate(*args,401))

    def test_invalid_inputs(self):
        for t,b in (([0,0],[1,2]),([0,1],[1]),([0,float('nan')],[1,2])):
            with self.assertRaises(ValueError):evaluate(t,b,'none',1,0,1)
        with self.assertRaises(ValueError):evaluate([0,1],[1,2],'none',0,0,1)
        with self.assertRaises(ValueError):error_profile('unknown',[0],1)

    def test_grid_and_excluded_beats(self):
        rows=[dict(accepted=True,r_time_s=i,tangent_delay_ms=200+i,slope_delay_ms=230+i) for i in range(3)]
        rows.append(dict(accepted=False))
        a,b=experiment(rows,seeds=(400,401))
        self.assertEqual(len(a),400)
        self.assertEqual(len(b),200)
        self.assertEqual((a,b),experiment(rows,seeds=(400,401)))

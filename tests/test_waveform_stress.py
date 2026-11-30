import unittest
import numpy as np
from experiments.waveform_stress import warp, clock_ms, experiment


def pulse_fixture():
    t=np.arange(2000)/500
    peaks=[250,750,1250]
    x=np.zeros_like(t)
    for r in peaks:
        u=t-r/500
        x-=50*(np.tanh((u-.2)/.025)-np.tanh((u-.4)/.025))
    return x,peaks


class WaveformStressTests(unittest.TestCase):
    def test_identity_and_no_mutation(self):
        x=np.arange(50,dtype=float);original=x.copy()
        y,valid=warp(x,500,np.zeros(50))
        np.testing.assert_array_equal(x,y)
        np.testing.assert_array_equal(x,original)
        self.assertTrue(valid.all())

    def test_integer_shift_and_support(self):
        x=np.arange(50,dtype=float)
        y,valid=warp(x,500,np.full(50,20.))
        np.testing.assert_allclose(y[10:],x[:-10],atol=1e-12)
        self.assertFalse(valid[:10].any())
        self.assertTrue(valid[10:].all())

    def test_fractional_shift_on_ramp(self):
        x=np.arange(50,dtype=float)
        y,_=warp(x,500,np.ones(50))
        np.testing.assert_allclose(y[1:],x[1:]-.5,atol=1e-12)

    def test_nonmonotonic_and_invalid_rejected(self):
        with self.assertRaises(ValueError):warp(np.arange(5),500,[0,-10,0,0,0])
        with self.assertRaises(ValueError):warp(np.arange(5),500,[0,0])
        with self.assertRaises(ValueError):clock_ms('bad',[0],1)

    def test_known_pulse_shift_and_zero_control(self):
        x,p=pulse_fixture()
        pairs,rows=experiment(x,p,500,profiles=('zero','plus_20'),windows=(21,),noise_runs=((0.,600),))
        self.assertEqual(len(rows),4)
        for r in rows:
            self.assertEqual(r['common_beats'],3)
            self.assertLess(r['oracle_corrected_baseline_mae_ms'],1e-8)
            self.assertEqual(r['lost_beats'],0)
        self.assertEqual(sum(r['supported'] for r in pairs),12)

    def test_noise_determinism_and_accounting(self):
        x,p=pulse_fixture()
        kwargs=dict(profiles=('plus_1',),windows=(11,),noise_runs=((2.,600),(2.,601)))
        a,b=experiment(x,p,500,**kwargs)
        self.assertEqual((a,b),experiment(x,p,500,**kwargs))
        for r in b:
            self.assertEqual(r['common_beats']+r['lost_beats'],r['baseline_accepted'])
            self.assertEqual(r['common_beats']+r['gained_beats'],r['shifted_accepted'])

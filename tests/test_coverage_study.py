import unittest
import numpy as np
from experiments.coverage_study import score_rows,experiment,load_protocol

class CoverageStudyTests(unittest.TestCase):
    def row(self,supported=True,base=True,after=True,error=0.):
        return dict(supported=supported,baseline_accepted=base,shifted_accepted=after,residual_ms=error)

    def test_rejections_cannot_improve_yield(self):
        rows=[self.row(error=0.),self.row(error=8.),self.row(after=False,error=None),self.row(base=False,error=None)]
        s=score_rows(rows,2)
        self.assertEqual(s['consistent_yield'],.25)
        self.assertEqual(s['pair_coverage'],.5)
        self.assertEqual(s['conditional_mae_ms'],4)
        rows[1]=self.row(after=False,error=None)
        t=score_rows(rows,2)
        self.assertEqual(t['conditional_mae_ms'],0)
        self.assertEqual(t['consistent_yield'],.25)

    def test_denominator_and_partition(self):
        s=score_rows([self.row(),self.row(error=3),self.row(after=False,error=None),self.row(supported=False)],2)
        self.assertEqual(s['supported'],3)
        self.assertEqual(s['unsupported'],1)
        self.assertEqual(s['within_tolerance']+s['returned_above_tolerance']+s['not_returned'],s['supported'])

    def test_no_results_are_missing_not_zero_error(self):
        s=score_rows([self.row(base=False,after=False,error=None)],2)
        self.assertIsNone(s['conditional_mae_ms'])
        self.assertEqual(s['consistent_yield'],0)
        self.assertIsNone(score_rows([],2)['consistent_yield'])

    def test_invalid_returned_values_rejected(self):
        with self.assertRaises(ValueError):score_rows([self.row(error=None)],2)
        with self.assertRaises(ValueError):score_rows([self.row()],-1)

    def test_identity_signal_and_support_denominator_fixed(self):
        t=np.arange(2000)/500;peaks=[250,750,1250]
        x=np.zeros_like(t)
        for r in peaks:
            u=t-r/500;x-=50*(np.tanh((u-.2)/.025)-np.tanh((u-.4)/.025))
        p=dict(quality_ratios=[1.5,3.,6.],shifts_ms=[0.,2.],interpolators=['linear','cubic'],tolerances_ms=[2.])
        pairs,metrics,base=experiment('fixture',x,peaks,500,p)
        self.assertEqual(len(metrics),24)
        self.assertEqual({r['supported'] for r in metrics},{3})
        for r in metrics:
            self.assertAlmostEqual(r['conditional_mae_ms'],0,places=8)
            self.assertEqual(r['consistent_yield'],1)
        self.assertEqual((pairs,metrics,base),experiment('fixture',x,peaks,500,p))

    def test_protocol_preserves_frozen_detector(self):
        p=load_protocol()
        self.assertEqual(p['settings']['polarity'],-1)
        self.assertEqual(p['records'],['s1_sit','s2_sit','s3_sit','s1_walk'])

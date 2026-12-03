import unittest
import numpy as np
from experiments.interpolation_cohort import resample,shifted_signal,experiment,analytic_check


def fixture():
    t=np.arange(2000)/500
    p=[250,750,1250]
    x=np.zeros_like(t)
    for r in p:
        u=t-r/500
        x-=50*(np.tanh((u-.2)/.025)-np.tanh((u-.4)/.025))
    return x,p


class InterpolationCohortTests(unittest.TestCase):
    def test_integer_identity_and_identical_support(self):
        x=np.random.default_rng(1).normal(size=100)
        for shift in (0,2,-2,20):
            a,va=shifted_signal(x,500,shift,'linear')
            b,vb=shifted_signal(x,500,shift,'cubic')
            np.testing.assert_array_equal(va,vb)
            np.testing.assert_allclose(a[va],b[vb],atol=1e-12)
            q=np.arange(len(x))[va]-int(shift/2)
            np.testing.assert_allclose(a[va],x[q],atol=1e-12)

    def test_linear_ramp_exact_fractional(self):
        x=3*np.arange(100.)+7;q=np.arange(100.)-.25
        for method in ('linear','cubic'):
            y,v=resample(x,q,method)
            np.testing.assert_allclose(y[v],3*q[v]+7,atol=1e-12)

    def test_cubic_analytic_sanity(self):
        rows=analytic_check()
        a=next(r for r in rows if r['interpolator']=='linear' and r['fraction_samples']==.5)
        b=next(r for r in rows if r['interpolator']=='cubic' and r['fraction_samples']==.5)
        self.assertLess(b['rmse'],a['rmse'])
        for r in rows:
            if r['fraction_samples']==0:self.assertEqual(r['rmse'],0)

    def test_invalid_inputs(self):
        for x,q,m in (([1,2,3],[0],'linear'),([1,2,3,4],[float('nan')],'linear'),([1,2,3,4],[0],'bad')):
            with self.assertRaises(ValueError):resample(x,q,m)
        with self.assertRaises(ValueError):shifted_signal([1,2,3,4],0,1,'linear')

    def test_fixed_cohort_exact_intersection_and_accounting(self):
        x,p=fixture()
        pairs,rows,cohort=experiment(x,p,500,windows=(11,21),shifts=(0.,1.,2.))
        sets=[]
        for row in rows:
            selected=[r for r in pairs if all(r[k]==row[k] for k in ('window_samples','interpolator','shift_ms','landmark'))]
            sets.append({r['beat_id'] for r in selected if r['common']})
            self.assertEqual(row['common_beats']+row['lost_beats'],row['baseline_supported_accepted'])
            self.assertEqual(row['common_beats']+row['gained_beats'],row['shifted_supported_accepted'])
            self.assertEqual(row['fixed_cohort_beats'],len(cohort))
            if row['shift_ms']==0:self.assertEqual(row['fixed_cohort_mae_ms'],0)
        self.assertEqual(set(cohort),set.intersection(*sets))
        self.assertEqual((pairs,rows,cohort),experiment(x,p,500,windows=(11,21),shifts=(0.,1.,2.)))

    def test_empty_cohort_is_reported_not_replaced(self):
        pairs,rows,cohort=experiment(np.ones(1000),[250],500,windows=(21,),shifts=(0.,1.))
        self.assertEqual(cohort,[])
        self.assertTrue(all(r['fixed_cohort_mae_ms'] is None for r in rows))

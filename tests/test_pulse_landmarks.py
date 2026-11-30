import unittest
from dataclasses import replace
import numpy as np
from experiments.pulse_landmarks import Settings, extract, summarize


def fixture():
    fs=500
    t=np.arange(2000)/fs
    peaks=[250,750,1250]
    # Smooth pulse with a known symmetric rising sigmoid around R+200 ms.
    x=np.zeros_like(t)
    for r in peaks:
        u=t-r/fs
        x += 100*(np.tanh((u-.2)/.025)-np.tanh((u-.4)/.025))/2
    return x,peaks,fs


class LandmarkTests(unittest.TestCase):
    def test_known_upstroke_and_tangent_order(self):
        x,p,fs=fixture()
        rows,_=extract(x,p,fs,Settings(polarity=1))
        self.assertEqual(sum(r['accepted'] for r in rows),3)
        for r in rows:
            self.assertAlmostEqual(r['slope_delay_ms'],200,delta=3)
            self.assertLess(r['tangent_delay_ms'],r['slope_delay_ms'])
            self.assertGreater(r['tangent_delay_ms'],140)

    def test_polarity_equivalence(self):
        x,p,fs=fixture()
        a,_=extract(x,p,fs,Settings(polarity=1))
        b,_=extract(-x,p,fs,Settings(polarity=-1))
        self.assertEqual(a,b)

    def test_constant_and_edge_rejected(self):
        rows,_=extract(np.ones(1000),[0,250,990],500)
        self.assertFalse(any(r['accepted'] for r in rows))
        self.assertEqual(rows[-1]['reason'],'record_boundary')

    def test_no_crossing_next_ecg(self):
        x,_,fs=fixture()
        rows,_=extract(x,[250,350],fs)
        self.assertEqual(rows[0]['reason'],'next_ecg_overlap')

    def test_invalid_settings_and_peaks(self):
        x,p,fs=fixture()
        for c in (Settings(smoothing_samples=4),Settings(polarity=0),Settings(search_end_ms=0)):
            with self.assertRaises(ValueError): extract(x,p,fs,c)
        for peaks in ([250,250],[-1], [len(x)], [2.5]):
            with self.assertRaises(ValueError): extract(x,peaks,fs)
        with self.assertRaises(ValueError): extract([np.nan]*50,[],500)

    def test_exact_sample_translation(self):
        x,p,fs=fixture()
        a,_=extract(x,p,fs,Settings(polarity=1))
        b,_=extract(np.roll(x,10),p,fs,Settings(polarity=1))
        for before,after in zip(a,b):
            self.assertAlmostEqual(after['slope_delay_ms']-before['slope_delay_ms'],20,places=8)
            self.assertAlmostEqual(after['tangent_delay_ms']-before['tangent_delay_ms'],20,places=8)

    def test_counts_and_determinism(self):
        x,p,fs=fixture()
        a,_=extract(-x,p,fs); b,_=extract(-x,p,fs)
        self.assertEqual(a,b)
        s=summarize(a)
        self.assertEqual(sum(s['reasons'].values()),s['total'])

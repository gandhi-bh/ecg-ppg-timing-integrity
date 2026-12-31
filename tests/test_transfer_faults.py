import unittest
from experiments.transfer_faults import frozen, paired, subject_average, SEEDS


class TransferTests(unittest.TestCase):
    def test_locked_records(self):
        self.assertEqual(set(frozen()["records"]), {f"s{i}_{a}" for i in (4,5,6) for a in ("sit","walk")})

    def test_pairing_and_missing_trials(self):
        rows = [dict(record="s4_sit", profile="linear", fault_ms=50, method=m,
                     seed=s, eligible=100, paired=80, mae_ms=err, yield_pct=70.)
                for s in SEEDS for m, err in (("local",8.),("median_line",2.))]
        self.assertEqual(paired(rows[::-1], ["s4_sit"])[0]["difference_ms"], -6)
        for bad in (rows[:-1], rows + [rows[0]]):
            with self.assertRaises(ValueError):
                paired(bad, ["s4_sit"])

    def test_subject_weights_ignore_beat_count(self):
        rows = [dict(record=n,difference_ms=d,paired=k) for n,d,k in
                [("s4_sit",1,10),("s4_walk",3,100),("s5_sit",4,20),("s5_walk",8,900)]]
        self.assertEqual(subject_average(rows), 4)
        with self.assertRaises(ValueError):
            subject_average(rows[:-1])

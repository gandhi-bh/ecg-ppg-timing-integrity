import csv,json,random,tempfile
from pathlib import Path
import unittest
from experiments.blinded_review import select_cases,import_reviews

class BlindedReviewTests(unittest.TestCase):
    def test_empty_strata_not_backfilled_and_selection_repeats(self):
        rows=[dict(accepted=True,beat_id=i) for i in range(10)]
        a,counts=select_cases(rows,4,random.Random(1))
        self.assertEqual(len(a),4)
        self.assertEqual(counts['rejected']['selected'],0)
        self.assertEqual((a,counts),select_cases(rows,4,random.Random(1)))

    def files(self,path,rows):
        key=path/'key.json';table=path/'annotations.csv'
        key.write_text(json.dumps([dict(case_id='case-001',accepted=True,tangent_delay_ms=200.)]))
        with table.open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=['case_id','reviewer','status','foot_ms']);w.writeheader();w.writerows(rows)
        return table,key

    def test_pending_stays_pending(self):
        with tempfile.TemporaryDirectory() as d:
            report=import_reviews(*self.files(Path(d),[dict(case_id='case-001',reviewer='',status='pending',foot_ms='')]))
            self.assertEqual(report['completed'],0)
            self.assertEqual(report['status'],'pending')
            self.assertIsNone(report['cases'][0]['absolute_disagreement_ms'])

    def test_marked_disagreement(self):
        with tempfile.TemporaryDirectory() as d:
            report=import_reviews(*self.files(Path(d),[dict(case_id='case-001',reviewer='Fixture reviewer',status='marked',foot_ms='207')]))
            self.assertEqual(report['cases'][0]['absolute_disagreement_ms'],7)
            self.assertFalse(report['cases'][0]['within_5ms'])
            self.assertTrue(report['cases'][0]['within_10ms'])

    def test_incomplete_or_invalid_annotations_fail(self):
        bad=[dict(case_id='case-001',reviewer='',status='marked',foot_ms='200'),
             dict(case_id='wrong',reviewer='R',status='marked',foot_ms='200'),
             dict(case_id='case-001',reviewer='R',status='marked',foot_ms='nan'),
             dict(case_id='case-001',reviewer='R',status='unclear',foot_ms='200')]
        with tempfile.TemporaryDirectory() as d:
            for row in bad:
                with self.subTest(row=row),self.assertRaises(ValueError):import_reviews(*self.files(Path(d),[row]))

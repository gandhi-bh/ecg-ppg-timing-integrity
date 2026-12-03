import json
from pathlib import Path
import tempfile
import unittest
from experiments.heldout_record import validate_frozen,verify_manifest,PROTOCOL,EXTRA_FILES
from experiments.dataset_audit import audit


class HeldoutRecordTests(unittest.TestCase):
    def test_frozen_protocol_matches_current_code(self):
        p=validate_frozen()
        self.assertEqual(p['selected_record'],'s2_sit')
        self.assertEqual(p['settings']['polarity'],-1)

    def test_changed_settings_fail_before_analysis(self):
        p=json.loads(PROTOCOL.read_text())
        p['settings']['polarity']=1
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'protocol.json';f.write_text(json.dumps(p))
            with self.assertRaisesRegex(ValueError,'settings changed'):validate_frozen(f)

    def test_changed_code_hash_fails(self):
        p=json.loads(PROTOCOL.read_text())
        p['code_sha256_utf8_lf']['experiments/pulse_landmarks.py']='0'*64
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'protocol.json';f.write_text(json.dumps(p))
            with self.assertRaisesRegex(ValueError,'implementation changed'):validate_frozen(f)

    def test_publisher_manifest_missing_or_wrong_pin(self):
        expected={'csv/s2_sit.csv':'a'*64}
        verify_manifest('a'*64+'  csv/s2_sit.csv',expected)
        for text in ('','b'*64+'  csv/s2_sit.csv','a'*64+'  csv/s1_sit.csv'):
            with self.assertRaises(ValueError):verify_manifest(text,expected)
        self.assertEqual(set(EXTRA_FILES),{'csv/s2_sit.csv','s2_sit.hea'})

    def test_audit_uses_header_identity(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);h=p/'sample.hea';c=p/'sample.csv'
            h.write_text('s2_sit 2 500 2\n')
            c.write_text('time,ecg,pleth_3,peaks\n2021-01-01T00:00:00.000000,1,2,0\n2021-01-01T00:00:00.002000,2,3,1\n')
            info,_=audit(c,h)
            self.assertEqual(info['record'],'s2_sit')
            self.assertTrue(info['raw_timestamp_timeline_accepted'])

import tempfile
from pathlib import Path
import unittest
from experiments.dataset_audit import audit

class AuditStructureTests(unittest.TestCase):
    def check_bad(self,header,rows):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);h=p/'r.hea';c=p/'r.csv'
            h.write_text('r 2 500 2\n')
            c.write_text(header+'\n'+rows)
            with self.assertRaises(ValueError):audit(c,h)

    def test_extra_cells_cannot_hide_nonfinite_values(self):
        self.check_bad('time,ecg,pleth_3,peaks','2021-01-01T00:00:00.000000,1,2,0,nan\n2021-01-01T00:00:00.002000,1,2,1,nan\n')

    def test_duplicate_column_cannot_overwrite_invalid_value(self):
        self.check_bad('time,ecg,pleth_3,peaks,ecg','2021-01-01T00:00:00.000000,nan,2,0,1\n2021-01-01T00:00:00.002000,nan,2,1,1\n')

    def test_missing_cell_rejected(self):
        self.check_bad('time,ecg,pleth_3,peaks','2021-01-01T00:00:00.000000,1,2\n2021-01-01T00:00:00.002000,1,2,1\n')

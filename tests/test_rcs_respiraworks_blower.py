import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from respiraworks_blower import verify
class RespiraWorksTest(unittest.TestCase):
    def test_pinned_source_and_reproducibility(self):
        report=verify()
        self.assertEqual(report["total_rows"],2035)
        self.assertFalse(report["fault_labels"])
        self.assertFalse(report["clinical_validation"])

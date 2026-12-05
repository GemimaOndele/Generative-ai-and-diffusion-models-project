from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.data_preflight import inspect_batch
from rcs.ingestion import SOURCE_AI4I

ROW={"UDI":"1","Type":"L","Air temperature [K]":"298","Process temperature [K]":"308",
     "Rotational speed [rpm]":"1400","Torque [Nm]":"40","Tool wear [min]":"10","Machine failure":"0"}

class PreflightTests(unittest.TestCase):
    def test_quality_and_no_raw_rejected_values(self):
        rows=[ROW,dict(ROW),{**ROW,"UDI":"2","Torque [Nm]":"PRIVATE-SYNTHETIC"},
              {**ROW,"UDI":"3","extra":"SECRET-FIXTURE"}]
        r=inspect_batch(rows,SOURCE_AI4I)
        self.assertEqual(r["counts"],{"accepted":1,"duplicate":1,"rejected":2})
        self.assertEqual(r["decision"],"REVIEW")
        self.assertNotIn("PRIVATE-SYNTHETIC",str(r))
        self.assertNotIn("SECRET-FIXTURE",str(r))
        self.assertFalse(r["ingested"])
    def test_unknown_source_and_empty(self):
        self.assertEqual(inspect_batch([ROW],{**SOURCE_AI4I,"licence":"unknown"})["decision"],"BLOCKED")
        self.assertEqual(inspect_batch([],SOURCE_AI4I)["decision"],"BLOCKED")
    def test_consistent_valid_and_nonfinite(self):
        self.assertEqual(inspect_batch([ROW],SOURCE_AI4I)["decision"],"PREFLIGHT_OK")
        self.assertEqual(inspect_batch([{**ROW,"Torque [Nm]":"nan"}],SOURCE_AI4I)["counts"]["rejected"],1)
        self.assertEqual(inspect_batch([{**ROW,"Process temperature [K]":"290"}],SOURCE_AI4I)["counts"]["rejected"],1)

if __name__=="__main__":
    unittest.main()

import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.synthetic_horizon import dataset,evaluate,forecast_case
class HorizonTests(unittest.TestCase):
    def test_independent_generated_trajectories(self):
        self.assertFalse(set(r[0] for r in dataset("train"))&set(r[0] for r in dataset("test")))
        report=evaluate()
        self.assertEqual((report["train"],report["test"]),(320,128))
        self.assertFalse(report["clinical_validation"])
        for row in report["horizons"]:
            self.assertTrue(0<=row["brier"]<=1)
    def test_probabilities_ordered_and_red_is_observed(self):
        for label in ("green","orange"):
            f=forecast_case({"seed":123,"label":label,"priority":True})
            p=[x["probability"] for x in f["horizons"]]
            self.assertTrue(all(0<=v<=1 for v in p))
            self.assertEqual(p,sorted(p))
        r=forecast_case({"seed":123,"label":"red","priority":True})
        self.assertTrue(r["already_critical"])
        self.assertTrue(all(x["probability"] is None for x in r["horizons"]))

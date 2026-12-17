import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.replay_forecast import forecast, evaluate
from rcs.equipment_monitor import DEVICES

class ReplayForecastTests(unittest.TestCase):
    def test_prefix_and_horizon(self):
        self.assertEqual(forecast([20,30,40],1)["index"],50)
        self.assertEqual(forecast([20,30,40],2)["index"],60)
        self.assertEqual(forecast([55,65,75],2)["state"],"red")
        self.assertIsNone(forecast([20,30,40])["clinical_failure_probability"])
        with self.assertRaises(ValueError):
            forecast([1,2,3],24)
    def test_abstention(self):
        for seq in ([1,2],[1,2,None],[1,float("nan"),3],[1,2,120]):
            self.assertEqual(forecast(seq)["state"],"gray")
            self.assertIsNone(forecast(seq)["index"])
    def test_evaluation(self):
        report=evaluate([d[3] for d in DEVICES])
        self.assertFalse(report["trained"])
        for row in report["results"].values():
            self.assertGreater(row["scored"],0)
            self.assertEqual(row["eligible"],row["scored"]+row["abstained"])
            self.assertEqual(sum(x["count"] for x in row["confusion"]),row["scored"])
            self.assertGreater(row["unknown_target"],0)

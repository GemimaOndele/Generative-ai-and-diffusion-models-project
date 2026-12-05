import unittest
from tools.rcs90_scenarios import report

class TestRCS90Scenarios(unittest.TestCase):
    def test_three_projections_and_no_claim(self):
        r=report()
        self.assertFalse(r["financial_claim"])
        self.assertEqual(r["decision"],"REVIEW_REQUIRED")
        self.assertEqual(set(r["hypothetical_scenarios"]),{"pessimiste","central","optimiste"})
        p,c,o=(r["hypothetical_scenarios"][k]["projection"] for k in ("pessimiste","central","optimiste"))
        self.assertEqual(p["gain_net_annuel_eur"],"-1548.00")
        self.assertEqual(c["gain_net_annuel_eur"],"330.00")
        self.assertEqual(o["gain_net_annuel_eur"],"5976.00")
        self.assertEqual(p["payback_mois"],"ND")
        self.assertEqual(c["payback_mois"],"7.74")
        self.assertEqual(o["payback_mois"],"1.09")
        self.assertEqual([r["hypothetical_scenarios"][k]["break_even_tasks_per_month"] for k in ("pessimiste","central","optimiste")],[2143,413,145])
    def test_reject_actual_label(self):
        import json,tempfile
        from pathlib import Path
        from tools.rcs90_scenarios import ASSUMPTIONS
        raw=json.loads(ASSUMPTIONS.read_text(encoding="utf-8"))
        raw["scenarios"]["central"]["H-01"]["status"]="mesuré"
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"input.json"
            p.write_text(json.dumps(raw),encoding="utf-8")
            with self.assertRaises(ValueError):
                report(assumptions=p)

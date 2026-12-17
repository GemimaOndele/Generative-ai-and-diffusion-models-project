import sys
import unittest
import hashlib
import base64
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.fleet_scenarios import catalogue,scenario,descriptors,scenario_descriptor,fusion,evaluate
class FleetTests(unittest.TestCase):
    def test_complete_catalogue(self):
        c=catalogue()
        self.assertEqual((c["scenarios"],c["objects"],c["test_scenarios"]),(72,504,24))
        self.assertFalse(set(d["seed"] for d in descriptors("train"))&set(d["seed"] for d in descriptors("test")))
        self.assertEqual(len({d["id"] for d in descriptors()}),72)
    def test_aligned_raw_integrity_and_fusion(self):
        r=scenario("SIM-001","red",2)
        self.assertEqual(len(r["modalities"]),7)
        self.assertTrue(r["scenario"]["priority"])
        self.assertEqual(r["evaluation_status"],"held_out_test")
        for row in r["modalities"]:
            self.assertTrue(row["id"].startswith("SIM-001-red-2"))
            self.assertEqual(row["label"],"red")
            self.assertEqual(hashlib.sha256(base64.b64decode(row["base64"])).hexdigest(),row["sha256"])
        self.assertEqual(fusion(["green"]*4+["red"]*3),"gray")
        self.assertEqual(fusion(["red"]*7),"red")
        image=next(row for row in r["modalities"] if row["modality"]=="image")
        self.assertIsNotNone(image["localization"])
        self.assertGreater(image["localization"]["width"],0)
        from rcs.multimodal_training_lab import synthetic_defect_box
        self.assertIsNone(synthetic_defect_box(bytes([100,100,100])*48*48))
    def test_evaluation(self):
        r=evaluate()
        for v in r["fusion"].values():
            self.assertEqual(sum(sum(row) for row in v["confusion"]),24)
            self.assertTrue(0<=v["accuracy"]<=1)

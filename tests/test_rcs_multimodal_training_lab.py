import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.multimodal_training_lab import MODALITIES,LABELS,TRAIN_N,TEST_N,sample,evaluate,example,_fit,_predict
class MultimodalTrainingTests(unittest.TestCase):
    def test_training_and_test_are_disjoint(self):
        r=evaluate()
        self.assertEqual(r["train_total"],378)
        self.assertEqual(r["test_total"],126)
        self.assertFalse(r["clinical_validation"])
        self.assertEqual(len(r["modalities"]),7)
        for modality in r["modalities"]:
            self.assertNotEqual(modality["train_sha256"],modality["test_sha256"])
            for model in modality["models"]:
                self.assertEqual(sum(sum(row) for row in model["confusion"]),18)
                self.assertTrue(0<=model["accuracy"]<=1)
    def test_examples_are_reproducible(self):
        for kind in MODALITIES:
            for label in LABELS:
                a=sample(kind,label,"test",0);b=sample(kind,label,"test",0)
                self.assertEqual(a["raw"],b["raw"])
                self.assertNotEqual(a["seed"],sample(kind,label,"train",0)["seed"])
                self.assertEqual(a["label"],label)
                x=example(kind,label,0)
                self.assertEqual(set(x["predictions"]),{"centroid","gaussian_nb"})
        rows=[sample("measurements",l,"train",i) for l in LABELS for i in range(TRAIN_N)]
        self.assertEqual(_predict(None,_fit(rows),"centroid"),"gray")

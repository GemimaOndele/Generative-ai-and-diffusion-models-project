import importlib.util
import unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("reward_prototype",Path(__file__).resolve().parents[1]/"experiments/preference_reward_model.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class RewardTests(unittest.TestCase):
    def test_synthetic_training_is_not_rlhf(self):
        r=m.selftest()
        self.assertEqual(r["scope"],"synthetic_algorithm_selftest")
        self.assertLess(r["train_loss_after"],r["train_loss_before"])
        self.assertFalse(r["llm_weights_changed"])
        self.assertFalse(r["deployment_approved"])
        self.assertFalse(set(r["train_cases"]) & set(r["test_cases"]))
    def test_no_fake_human_training(self):
        with self.assertRaises(ValueError):
            m.fit({"version":m.VERSION,"scope":"synthetic_authored_candidates","reviewer_accounts":0,"cases":[]})

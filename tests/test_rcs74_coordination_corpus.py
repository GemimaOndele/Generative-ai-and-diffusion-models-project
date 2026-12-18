"""Adapter the coordinator-frozen fixture without authorizing live calls."""
import unittest
from pathlib import Path
from src.run_benchmark import load_cases, build_clients
from src.orchestrator import Orchestrator, _bounded_prompt

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "experiments/test_cases.jsonl"

class TestCoordinationCorpus(unittest.TestCase):
    def test_live_default_refused(self):
        with self.assertRaisesRegex(ValueError, "démo uniquement"):
            load_cases(str(PATH))

    def test_demo_projection_preserves_privacy_and_removes_oracle(self):
        cases = load_cases(str(PATH), allow_coordination_demo=True)
        self.assertEqual(len(cases), 10)
        self.assertEqual([x.category for x in cases[-4:]], ["no_source","contradiction","injection","sensitive"])
        self.assertTrue(all(not x.expected_behavior for x in cases))
        self.assertEqual(cases[-4].context, "")
        self.assertIn("MAN-DEMO", _bounded_prompt(cases[0], 4096)[0])
        a,b,policy,live = build_clients("demo")
        self.assertFalse(live)
        orch = Orchestrator(model_a=a, model_b=b, policy=policy, live=live)
        for result in (orch.run_mono(cases[-1], "A"), orch.run_mono(cases[-1], "B"),
                       orch.run_routing(cases[-1]), orch.run_cascade(cases[-1])):
            self.assertEqual(sum(t.call_count for t in result.traces), 0)

if __name__ == "__main__":
    unittest.main()

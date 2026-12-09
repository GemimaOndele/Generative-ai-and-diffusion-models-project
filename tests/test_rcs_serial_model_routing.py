from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.hosted_assistant import select_model, MODEL, SECONDARY_MODEL

class SerialRoutingTests(unittest.TestCase):
    def test_strict_scope(self):
        messages=[{"role":"system","content":"In English."},{"role":"user","content":"What is RoboCare AI?"}]
        self.assertEqual(select_model(messages,{"scope":"role_navigation"},True),SECONDARY_MODEL)
        self.assertEqual(select_model(messages,{"scope":"role_navigation"},False),MODEL)
        self.assertEqual(select_model(messages,{"scope":"synthetic_replay_only"},True),MODEL)
        self.assertEqual(select_model([{"role":"system","content":"En français."},messages[-1]],{"scope":"role_navigation"},True),MODEL)
        self.assertEqual(select_model([messages[0],{"role":"user","content":"What is the failure risk?"}],{"scope":"role_navigation"},True),MODEL)
        self.assertEqual(select_model([messages[0],messages[-1],{"role":"assistant","content":"test"},messages[-1]],{"scope":"role_navigation"},True),MODEL)

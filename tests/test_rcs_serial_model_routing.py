from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.hosted_assistant import select_model, MODEL, SECONDARY_MODEL, HostedAssistant
from unittest.mock import Mock
import io
import json

class SerialRoutingTests(unittest.TestCase):
    def test_strict_scope(self):
        messages=[{"role":"system","content":"In English."},{"role":"user","content":"What is RoboCare AI?"}]
        self.assertEqual(select_model(messages,{"scope":"role_navigation"},True),SECONDARY_MODEL)
        self.assertEqual(select_model(messages,{"scope":"role_navigation"},False),MODEL)
        self.assertEqual(select_model(messages,{"scope":"synthetic_replay_only"},True),MODEL)
        self.assertEqual(select_model([{"role":"system","content":"En français."},messages[-1]],{"scope":"role_navigation"},True),MODEL)
        self.assertEqual(select_model([messages[0],{"role":"user","content":"What is the failure risk?"}],{"scope":"role_navigation"},True),MODEL)
        self.assertEqual(select_model([messages[0],messages[-1],{"role":"assistant","content":"test"},messages[-1]],{"scope":"role_navigation"},True),MODEL)

class VoiceStreamingTests(unittest.TestCase):
    def setUp(self):
        self.engine=HostedAssistant(".")
        self.engine._opener=Mock()
        self.messages=[{"role":"user","content":"Test"}]
    @staticmethod
    def event(content=None,reason=None):
        return ("data: "+json.dumps({"choices":[{"delta":{"content":content},"finish_reason":reason}]})+"\n\n").encode()
    def test_real_chunks_joined_and_finish(self):
        self.engine._opener.open.return_value=io.BytesIO(self.event("Bon")+self.event("jour.")+self.event(reason="stop")+b"data: [DONE]\n\n")
        self.assertEqual(self.engine.generate_voice_part(self.messages),("Bonjour.","stop"))
        request=self.engine._opener.open.call_args.args[0]
        self.assertTrue(json.loads(request.data)["stream"])
    def test_partial_survives_timeout(self):
        class Stream(io.BytesIO):
            def readline(self,*args):
                line=super().readline(*args)
                if not line:
                    raise TimeoutError("fixture")
                return line
        self.engine._opener.open.return_value=Stream(self.event("Texte partiel"))
        self.assertEqual(self.engine.generate_voice_part(self.messages),("Texte partiel","stream_interrupted"))
    def test_no_tokens_is_not_a_fake_answer(self):
        self.engine._opener.open.return_value=io.BytesIO(b"data: [DONE]\n\n")
        with self.assertRaises(ValueError):
            self.engine.generate_voice_part(self.messages)

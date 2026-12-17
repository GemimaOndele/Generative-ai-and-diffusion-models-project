import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.long_answer import complete_answer
class LongAnswerTests(unittest.TestCase):
    def setUp(self):
        self.messages=[{"role":"system","content":"system"},{"role":"user","content":"List all steps"}]
    def test_preserves_text_and_continues(self):
        outputs=iter([("a"*900,"length"),("last step","stop")])
        answer,complete,reason=complete_answer(self.messages,lambda _:next(outputs))
        self.assertEqual(answer,"a"*900+"\nlast step")
        self.assertTrue(complete)
        self.assertEqual(reason,"stop")
    def test_limit_is_explicit(self):
        outputs=iter([("first","length"),("second","length")])
        self.assertEqual(complete_answer(self.messages,lambda _:next(outputs),2),("first\nsecond",False,"resource_budget"))
    def test_partial_survives_error(self):
        def generate(messages):
            if len(messages)==2:return "first","length"
            raise OSError()
        self.assertEqual(complete_answer(self.messages,generate),("first",False,"engine_error"))

    def test_partial_progress_is_monotonic(self):
        outputs=iter([("first step","length"),("last step","stop")])
        progress=[]
        result=complete_answer(self.messages,lambda _:next(outputs),on_progress=progress.append)
        self.assertEqual(progress,["first step","first step\nlast step"])
        self.assertEqual(result,("first step\nlast step",True,"stop"))

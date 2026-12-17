"""Pronunciation aliases sent to text-to-speech (never displayed): RoboCare AI -> « Robotquère éyaye » in French."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest

UI = Path(__file__).resolve().parents[1] / "src" / "rcs" / "ui"


def speech(cases):
    source = (UI / "equipment_ui.js").read_text(encoding="utf-8")
    m = re.search(r"function robocareSpeechText\(value,lang\)\{.*?\n\}\n", source, re.S)
    assert m, "robocareSpeechText not found"
    script = m.group(0) + "console.log(JSON.stringify(" + json.dumps(cases, ensure_ascii=False) + ".map(([t,l])=>robocareSpeechText(t,l))));"
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


@unittest.skipUnless(shutil.which("node"), "node is required")
class SpeechAliasTests(unittest.TestCase):
    def test_french_says_robotquere_eyaye(self):
        got = speech([["Bonjour, je suis RoboCare AI.", "fr-FR"],
                      ["Ouvrez RoboCare  AI pour commencer", "fr-FR"],
                      ["robocare ai", "fr"],
                      ["RoboCare Sentinel suit le parc.", "fr-FR"]])
        self.assertEqual(got, ["Bonjour, je suis Robotquère éyaye.",
                               "Ouvrez Robotquère éyaye pour commencer",
                               "Robotquère éyaye",
                               "Robotquère Sentinel suit le parc."])

    def test_english_and_displayed_text_are_untouched(self):
        self.assertEqual(speech([["Hello, I am RoboCare AI.", "en-US"]]), ["Hello, I am RoboCare AI."])
        # The alias lives only in the speech function: the displayed name stays « RoboCare AI ».
        html = (UI / "demo_roles.html").read_text(encoding="utf-8")
        self.assertNotIn("Robotquère", html)
        self.assertIn("RoboCare AI", html)

    def test_chat_alias_only_in_software_context(self):
        self.assertEqual(speech([["Un chat dort.", "fr-FR"], ["Ouvrez le chat.", "fr-FR"]]),
                         ["Un chat dort.", "Ouvrez le tchat."])


if __name__ == "__main__":
    unittest.main()

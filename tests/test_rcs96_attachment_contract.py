"""RCS-96: attachment picker must not advertise unimplemented PDF/DOCX extraction."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "src" / "rcs" / "ui" / "equipment_ui.js"


class AttachmentContractTests(unittest.TestCase):
    def test_picker_and_validator_advertise_the_same_supported_documents(self):
        source = UI.read_text(encoding="utf-8")
        picker = re.search(r'attachmentInput\\.accept="([^"]+)"', source)
        self.assertIsNotNone(picker)
        accept = picker.group(1)
        self.assertIn(".txt", accept)
        self.assertIn(".csv", accept)
        self.assertIn(".md", accept)
        self.assertIn(".log", accept)
        self.assertNotIn(".pdf", accept)
        self.assertNotIn(".docx", accept)
        validator = re.search(r'const supported=/\\.\\(([^)]+)\\)\\$/i\\.test\\(file\\.name\\)', source)
        self.assertIsNotNone(validator)
        extensions = set(validator.group(1).split("|"))
        self.assertEqual(extensions, {"txt", "csv", "md", "log"})

    def test_text_insertion_remains_explicit_and_bounded(self):
        source = UI.read_text(encoding="utf-8")
        self.assertIn("window.confirm", source)
        self.assertIn("slice(0,1800)", source)
        self.assertIn("Contenu non fiable", source)


if __name__ == "__main__":
    unittest.main()

"""RCS-96: attachment picker must not advertise unimplemented PDF/DOCX extraction."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "src" / "rcs" / "ui" / "equipment_ui.js"


class AttachmentContractTests(unittest.TestCase):
    def test_picker_and_validator_advertise_the_same_supported_documents(self):
        source = UI.read_text(encoding="utf-8")
        picker = next(line for line in source.splitlines() if "attachmentInput.accept=" in line)
        accept = picker.split('"')[1]
        for extension in (".txt", ".csv", ".md", ".log"):
            self.assertIn(extension, accept)
        self.assertNotIn(".pdf", accept)
        self.assertNotIn(".docx", accept)
        validator = next(line for line in source.splitlines() if "const isText=" in line)
        self.assertIn(r"/\.(txt|csv|md|log)$/i", validator)
        self.assertIn("isMedia=", source)

    def test_renamed_binary_documents_are_rejected_by_content(self):
        source = UI.read_text(encoding="utf-8")
        self.assertIn("async function isSupportedTextFile(file)", source)
        self.assertIn('ascii.includes("%PDF-")', source)
        self.assertIn("await file.arrayBuffer()", source)
        self.assertNotIn("file.slice(0,4096)", source)
        self.assertIn("isZip", source)
        self.assertIn("isOle", source)
        self.assertIn('new TextDecoder("utf-8",{fatal:true})', source)
        self.assertIn("isText&&!await isSupportedTextFile(file)", source)

    def test_text_insertion_remains_explicit_and_bounded(self):
        source = UI.read_text(encoding="utf-8")
        self.assertIn("window.confirm", source)
        self.assertIn("slice(0,1800)", source)
        self.assertIn("contenu non fiable", source)


if __name__ == "__main__":
    unittest.main()

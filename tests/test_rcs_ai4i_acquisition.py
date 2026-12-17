"""Bounded pinned-source acquisition: reject bad data before writing."""
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.ai4i_snapshot import install_ai4i_archive, ARCHIVE_LIMIT

class AcquisitionTests(unittest.TestCase):
    def test_bad_archive_and_unapproved_csv_never_replace_target(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"ai4i2020.csv"
            p.write_bytes(b"existing")
            for payload in (b"not a zip",b"x"*(ARCHIVE_LIMIT+1)):
                with self.assertRaises(ValueError):
                    install_ai4i_archive(payload,p)
                self.assertEqual(p.read_bytes(),b"existing")
            for name in ("unrelated.csv","ai4i2020.csv"):
                stream=io.BytesIO()
                with zipfile.ZipFile(stream,"w") as z:
                    z.writestr(name,b"unapproved")
                with self.assertRaises(ValueError):
                    install_ai4i_archive(stream.getvalue(),p)
                self.assertEqual(p.read_bytes(),b"existing")

if __name__=="__main__":
    unittest.main()

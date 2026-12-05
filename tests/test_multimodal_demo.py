import json
import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.multimodal_demo import benchmark, digest, fixtures, ingest, run


class MultimodalDemoTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_four_modalities(self):
        result = run(self.root)
        self.assertEqual(result['objects'], 4)
        self.assertEqual(result['modalities']['series']['mean'], 11)
        self.assertEqual(result['modalities']['image']['width_px'], 2)
        self.assertEqual(result['modalities']['audio']['duration_s'], .1)
        self.assertFalse(result['model_inference'])
        self.assertEqual(json.loads((self.root/'gold'/'summary.json').read_text()), result)

    def test_integrity(self):
        run(self.root)
        for path in (self.root/'bronze').iterdir():
            self.assertEqual(digest(path.read_bytes()), path.name)
            self.assertEqual(json.loads((self.root/'silver'/(path.name+'.json')).read_text())['sha256'], path.name)

    def test_replay(self):
        a = run(self.root)
        self.assertEqual(a, run(self.root))
        self.assertEqual(len(list((self.root/'bronze').iterdir())), 4)

    def test_unauthorized_refused_before_storage(self):
        for kind, data in [('video', b'x'), ('text', b'not approved')]:
            with self.assertRaises(ValueError):
                ingest(self.root, kind, data)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_corruption_rejected(self):
        run(self.root)
        (self.root/'bronze'/digest(fixtures()['text'])).write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError, 'integrity'):
            run(self.root)

    def test_benchmark(self):
        report = benchmark(self.root, repetitions=2)
        self.assertEqual(report['objects_per_trial'], 8)
        self.assertEqual(len(report['trials']), 3)
        self.assertTrue(all(x['sqlite_db_bytes'] > 0 for x in report['trials']))


if __name__ == '__main__':
    unittest.main()

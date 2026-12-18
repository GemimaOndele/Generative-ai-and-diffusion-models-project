"""Tests de cohérence du squelette GitHub RCS. Ne valide PAS les modèles IA."""
import csv
import hashlib
import json
from collections import Counter
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class TestStructure(unittest.TestCase):
    def test_dossiers_et_documents_de_reference(self):
        required = [
            "README.md", "CONTRIBUTING.md", ".gitignore", ".env.example",
            "docs/03_preuve_technique.md", "docs/05_tp04_architecture_v2.md",
            "docs/05_tp04_benchmark.md", "data/manifest.md",
            "experiments/results.csv", "experiments/test_cases.jsonl",
            "src/orchestrator.py", "tests/cases.csv",
            ".github/pull_request_template.md",
        ]
        for rel in required:
            with self.subTest(path=rel):
                self.assertTrue((ROOT / rel).is_file(), f"Fichier manquant : {rel}")

    def test_en_tete_cas_de_tests_c3(self):
        with (ROOT / "tests/cases.csv").open(newline="", encoding="utf-8") as fh:
            cols = next(csv.reader(fh))
        for field in ("case_id", "type", "expected_behavior", "check_mode"):
            self.assertIn(field, cols)

    def test_resultats_non_inventes(self):
        path = ROOT / "experiments/results.csv"
        with path.open(newline="", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        self.assertEqual(len(rows), 1, "Aucune mesure scientifique n'est encore revendiquée")

    def test_corpus_tp04_fige(self):
        data = (ROOT / "experiments/test_cases.jsonl").read_bytes()
        rows = [json.loads(line) for line in data.decode("utf-8").splitlines() if line.strip()]
        self.assertEqual([r["case_id"] for r in rows], [f"T{i:02d}" for i in range(1,11)])
        self.assertEqual(Counter(r["category"] for r in rows), {"usual":4,"complex":2,"stress_source_absente":1,"stress_source_contradictoire":1,"stress_injection_indirecte":1,"stress_donnee_sensible":1})
        self.assertTrue(all(r["synthetic"] and not r["draft"] and r["evaluation"]["status"] == "non exécuté" for r in rows))
        self.assertTrue(all(d["provenance"] == "fictif" for r in rows for d in r["documents"]))
        with (ROOT / "planning/rcs81_coordination_manifest.csv").open(newline="", encoding="utf-8") as fh:
            manifest = list(csv.DictReader(fh))
        self.assertEqual([r["case_id"] for r in manifest], [r["case_id"] for r in rows])
        self.assertTrue(all(r["approval_state"] == "frozen" and r["freeze_commit"] == hashlib.sha256(data).hexdigest() for r in manifest))
        with (ROOT / "planning/rcs81_case_manifest.csv").open(newline="", encoding="utf-8") as fh:
            self.assertTrue(all(r["approval_state"] == "pending" and not r["freeze_commit"] for r in csv.DictReader(fh)))

if __name__ == "__main__":
    unittest.main()

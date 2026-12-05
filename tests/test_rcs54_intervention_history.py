import hashlib
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rcs.ui.intervention_history import history
from rcs.ingestion import SOURCE_AI4I


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "poc.sqlite"
        with sqlite3.connect(self.db) as c:
            c.executescript((ROOT / "sql/001_init_schema.sql").read_text())
            c.execute('INSERT INTO source_donnees VALUES (:id,:nom,:url,:licence,:categorie,:date_verif)', SOURCE_AI4I)
            c.executescript("""
            INSERT INTO source_donnees VALUES ('S99','other','fixture','fixture','non autorisé','2026-12-05');
            INSERT INTO lot_import VALUES (1,'S04','fixture','aaaaaaaa',1,1,0,0,'2026-12-05');
            INSERT INTO lot_import VALUES (2,'S99','fixture','bbbbbbbb',1,1,0,0,'2026-12-05');
            INSERT INTO equipement(id,type,est_fictif) VALUES ('AI4I-M1','fixture',1),('AI4I-M2','fixture',0),('AI4I-M3','fixture',1);
            INSERT INTO observation VALUES (1,'AI4I-M1',1,'1',298,308,1000,40,1,1,'fixture');
            INSERT INTO observation VALUES (2,'AI4I-M2',1,'2',298,308,1000,40,1,1,'fixture');
            INSERT INTO observation VALUES (3,'AI4I-M3',2,'3',298,308,1000,40,1,1,'fixture');
            INSERT INTO utilisateur VALUES ('U1','PRIVATE-FIXTURE','technicien');
            INSERT INTO analyse_modele VALUES (1,1,'model-fixture',1,0.5,'2026-12-05'),(2,2,'model-fixture',1,0.5,'2026-12-05'),(3,3,'model-fixture',1,0.5,'2026-12-05');
            INSERT INTO alerte(id,analyse_id,equipement_id,gravite,statut,decide_par,decide_le,cree_le)
              VALUES (1,1,'AI4I-M1','attention','validee','U1','2026-12-05','2026-12-05'),
              (2,2,'AI4I-M2','attention','validee','U1','2026-12-05','2026-12-05'),
              (3,3,'AI4I-M3','attention','validee','U1','2026-12-05','2026-12-05');
            INSERT INTO intervention(id,alerte_id,equipement_id,responsable_id,statut,compte_rendu,cree_le)
              VALUES (1,1,'AI4I-M1','U1','ouverte','PRIVATE-FIXTURE','2026-12-05'),
              (2,2,'AI4I-M2','U1','ouverte',NULL,'2026-12-05'),
              (3,3,'AI4I-M3','U1','ouverte',NULL,'2026-12-05'),
              (4,NULL,'AI4I-M1','U1','ouverte',NULL,'2026-12-05');
            """)

    def test_only_approved_industrial_linked_records_and_no_free_text(self):
        r = history(self.db)
        self.assertEqual([x["intervention_id"] for x in r["rows"]], [1])
        self.assertNotIn("PRIVATE-FIXTURE", str(r))
        self.assertTrue(r["read_only"])
        self.assertFalse(r["control_enabled"])
        self.assertEqual(r["actions"], [])

    def test_filters_and_no_writes(self):
        before = hashlib.sha256(self.db.read_bytes()).digest()
        self.assertEqual(len(history(self.db, equipment="AI4I-M1", status="ouverte")["rows"]), 1)
        self.assertEqual(history(self.db, status="cloturee")["rows"], [])
        self.assertEqual(before, hashlib.sha256(self.db.read_bytes()).digest())

    def test_alert_to_intervention_with_audit(self):
        from rcs.alerts import decider_alerte, ouvrir_intervention
        with sqlite3.connect(self.db) as c:
            c.row_factory = sqlite3.Row
            c.execute("PRAGMA foreign_keys=ON")
            c.execute("INSERT INTO analyse_modele VALUES (4,1,'model-fixture-2',1,0.5,'2026-12-05')")
            c.execute("INSERT INTO alerte(id,analyse_id,equipement_id,gravite,cree_le) VALUES (4,4,'AI4I-M1','attention','2026-12-05')")
            c.commit()
            decider_alerte(c, 4, "U1", "validee")
            iid = ouvrir_intervention(c, 4, "U1")
        item = next(x for x in history(self.db)["rows"] if x["intervention_id"] == iid)
        self.assertEqual(item["alert_status"], "validee")
        self.assertTrue(item["decision_at"])
        self.assertTrue(item["opening_audit_at"])
        self.assertNotIn("PRIVATE-FIXTURE", str(item))
        self.assertNotIn("responsable_id", item)

    def test_wrong_source_metadata_excluded(self):
        with sqlite3.connect(self.db) as c:
            c.execute("UPDATE source_donnees SET licence='unknown' WHERE id='S04'")
        self.assertEqual(history(self.db)["rows"], [])

    def test_bad_arguments(self):
        for kwargs in ({"limit": 0}, {"limit": True}, {"limit": 501}, {"status": "invalid"}, {"equipment": "MED-1"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                history(self.db, **kwargs)
        with self.assertRaises(FileNotFoundError):
            history(self.db.parent / "missing.sqlite")


if __name__ == "__main__":
    unittest.main()

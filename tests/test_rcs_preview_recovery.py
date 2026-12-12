from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.preview_recovery import snapshot,restore,FILES
from rcs.demo_persistence import SQLiteDemoWorkflow
from rcs.inventory_demo import Inventory
from rcs.access_policy import Principal,Role

def principal(role):
    return Principal("DEMO-"+role.value,"DEMO",frozenset({"RAD"}),role)

class PreviewRecoveryTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            workflow=SQLiteDemoWorkflow(root/"live")
            workflow.advance(principal(Role.OPERATOR),"DEMO-INCIDENT","report")
            stock=Inventory(root/"live"/FILES[1])
            request=stock.submit(principal(Role.PROCUREMENT),[{"sku":"P-001","quantity":3}])
            stock.advance(principal(Role.FINANCE),request["id"],"approve")
            stock.advance(principal(Role.PROCUREMENT),request["id"],"order")
            stock.advance(principal(Role.PROCUREMENT),request["id"],"receive")
            stock.db.close()
            manifest=snapshot(root/"live",root/"backup")
            self.assertEqual(set(manifest["databases"]),set(FILES))
            restore(root/"backup",root/"restored")
            reopened=SQLiteDemoWorkflow(root/"restored")
            self.assertEqual(reopened.event_count(),1)
            restored=Inventory(root/"restored"/FILES[1])
            try:
                data=restored.snapshot(principal(Role.ADMIN))
                self.assertEqual(next(x for x in data["items"] if x["sku"]=="P-001")["quantity"],11)
                self.assertEqual(data["requests"][0]["state"],"received")
                self.assertEqual(len(data["events"]),4)
            finally:
                restored.db.close()
            with self.assertRaises(FileExistsError):
                restore(root/"backup",root/"restored")
            with (root/"backup"/FILES[1]).open("ab") as f:
                f.write(b"alteration")
            with self.assertRaises(ValueError):
                restore(root/"backup",root/"invalid")
            self.assertFalse((root/"invalid").exists())

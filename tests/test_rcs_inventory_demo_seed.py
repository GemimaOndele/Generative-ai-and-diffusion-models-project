import tempfile
import unittest
from pathlib import Path

from rcs.access_policy import Principal, Role
from rcs.inventory_demo import Inventory, seed_demo_inventory


class SeedInventoryDemoTests(unittest.TestCase):
    def test_seed_persists_five_fictional_states_and_preserves_existing_database(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "rcs_inventory_demo.sqlite"
            result = seed_demo_inventory(path)
            self.assertEqual(result["requests"], 5)
            buyer = Principal("demo", "DEMO", frozenset({"RAD"}), Role.PROCUREMENT)
            inv = Inventory(path)
            try:
                snapshot = inv.snapshot(buyer)
                self.assertEqual({row["state"]: row["total_cents"] for row in snapshot["requests"]},
                                 {"submitted": 7000, "approved": 16500, "ordered": 24000,
                                  "received": 58000, "rejected": 250000})
                stock = {row["sku"]: row["quantity"] for row in snapshot["items"]}
                self.assertEqual(stock["P-001"], 20)
                self.assertEqual(stock["P-004"], 7)
                self.assertEqual(len(snapshot["events"]), 12)
                with self.assertRaises(FileExistsError):
                    seed_demo_inventory(path)
                self.assertEqual(inv.snapshot(buyer), snapshot)
            finally:
                inv.db.close()

    def test_does_not_replace_preexisting_file(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "rcs_inventory_demo.sqlite"
            path.write_bytes(b"existing file")
            with self.assertRaises(FileExistsError):
                seed_demo_inventory(path)
            self.assertEqual(path.read_bytes(), b"existing file")


if __name__ == "__main__":
    unittest.main()

"""Unit tests for the read-only migration preflight (no database needed)."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("preflight", ROOT / "scripts" / "rcs_pg_migration_preflight.py")
preflight = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preflight)


class PreflightTests(unittest.TestCase):
    def test_versions_are_ordered_v1_to_v10(self):
        versions = [preflight.version_key(p) for p in preflight.migration_files()]
        self.assertEqual(versions, sorted(versions))
        self.assertEqual(versions[0], (1, 0))
        self.assertIn((8, 1), versions)
        self.assertEqual(versions[-1], (10, 0))

    def test_v9_and_v10_objects_and_append_only_grants(self):
        v9 = preflight.expected_objects((ROOT / "sql" / "rcs_demo_postgres_v9_assignment.sql").read_text(encoding="utf-8"))
        self.assertEqual(v9["tables"], [["rcs_demo", "demo_assignment"]])
        self.assertEqual(v9["indexes"], [["rcs_demo", "demo_assignment_resource"]])
        self.assertEqual(sorted(g[2] for g in v9["grants"]), ["INSERT", "SELECT"])
        v10 = preflight.expected_objects((ROOT / "sql" / "rcs_demo_postgres_v10_planning.sql").read_text(encoding="utf-8"))
        self.assertEqual(v10["tables"], [["rcs_demo", "demo_planning_event"]])
        self.assertNotIn("UPDATE", {g[2] for g in v10["grants"]})
        self.assertNotIn("DELETE", {g[2] for g in v10["grants"]})
        # BIGSERIAL insert needs USAGE on the sequence: checked, not only the table grants.
        self.assertEqual(v10["sequence_grants"], [["rcs_demo", "demo_planning_event_ordinal_seq", "USAGE"]])
        self.assertEqual(v9["sequence_grants"], [])

    def test_added_columns_are_detected(self):
        v7 = preflight.expected_objects((ROOT / "sql" / "rcs_demo_postgres_v7_interface.sql").read_text(encoding="utf-8"))
        self.assertEqual({c[2] for c in v7["columns"]}, {"ui_locale", "notice_level", "notice_filter"})

    def test_compare_flags_lost_rows_only(self):
        before = {"row_counts": {"demo_event": 10, "stock_item": 6}}
        self.assertEqual(preflight.compare(before, {"row_counts": {"demo_event": 12, "stock_item": 6}}), [])
        self.assertEqual(preflight.compare(before, {"row_counts": {"demo_event": 9, "stock_item": 6}}), ["demo_event: 10 -> 9 rows"])
        self.assertEqual(preflight.compare(before, {"row_counts": {"demo_event": 10}}), ["stock_item: missing after (6 rows before)"])


if __name__ == "__main__":
    unittest.main()

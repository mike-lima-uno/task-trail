import shutil
import tempfile
import unittest
from pathlib import Path

from task_trail.workspace import ensure_data_folder, old_layout, open_store

ROOT = Path(__file__).resolve().parent.parent


class OpenStoreTest(unittest.TestCase):
    """The folders each combination of --test and --sqlite uses."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        shutil.copytree(
            ROOT / "sample" / "data", self.root / "sample" / "data"
        )

    def tearDown(self):
        shutil.rmtree(self.root)

    def test_default_is_json_in_data(self):
        store = open_store(False, False, root=self.root)
        self.assertEqual(store.backend.dir, self.root / "data" / "json")
        self.assertEqual(store.tasks(), [])

    def test_test_mode_copies_the_demo(self):
        store = open_store(True, False, root=self.root)
        self.assertEqual(store.backend.dir, self.root / "sample" / "json")
        self.assertGreaterEqual(len(store.tasks()), 20)
        store.update("1005", {"prio": 9})
        again = open_store(True, False, root=self.root)
        self.assertEqual(
            next(t for t in again.tasks() if t["id"] == "1005")["prio"], 9
        )
        fresh = open_store(True, False, reset=True, root=self.root)
        self.assertNotEqual(
            next(t for t in fresh.tasks() if t["id"] == "1005")["prio"], 9
        )

    def test_sqlite_production_starts_empty(self):
        store = open_store(False, True, root=self.root)
        db = self.root / "data" / "sqlite" / "tasktrail.db"
        self.assertEqual(store.backend.path, db)
        self.assertTrue(db.exists())
        self.assertEqual(store.tasks(), [])

    def test_sqlite_test_starts_with_the_demo(self):
        store = open_store(True, True, root=self.root)
        db = self.root / "sample" / "sqlite" / "tasktrail.db"
        self.assertEqual(store.backend.path, db)
        self.assertGreaterEqual(len(store.tasks()), 20)
        self.assertEqual(store.problems(), [])

    def test_data_folder_is_created_once(self):
        made = ensure_data_folder(self.root)
        self.assertIn("data/json/done/", made)
        self.assertIn("data/sqlite/", made)
        self.assertIn("data/json/settings.json", made)
        self.assertTrue((self.root / "data" / "json" / "tasks.jsonl").exists())
        self.assertEqual(ensure_data_folder(self.root), [])

    def test_restore_points_live_next_to_the_data(self):
        for test, sqlite, folder in (
            (False, False, "data"),
            (False, True, "data"),
            (True, False, "sample"),
            (True, True, "sample"),
        ):
            store = open_store(test, sqlite, root=self.root)
            self.assertEqual(store.restore_dir, self.root / folder / "restore")

    def test_old_layout_is_detected(self):
        (self.root / "data").mkdir()
        (self.root / "data" / "tasks.jsonl").write_text("")
        self.assertEqual(old_layout(self.root), ["tasks.jsonl"])


if __name__ == "__main__":
    unittest.main()

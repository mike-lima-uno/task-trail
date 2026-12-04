import datetime as dt
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from task_trail.store import (
    Store,
    ValidationError,
    init_data_dir,
    normalize,
    task_errors,
)

ROOT = Path(__file__).resolve().parent.parent
TODAY = dt.date(2026, 12, 4)


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.data = self.tmp / "data"
        init_data_dir(self.data, ROOT / "sample-data")
        self.store = Store(self.data)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_sample_data_is_valid(self):
        self.assertEqual(Store(ROOT / "sample-data").problems(), [])

    def test_init_does_not_overwrite(self):
        self.assertFalse(init_data_dir(self.data, ROOT / "sample-data"))

    def test_create_assigns_next_numeric_id(self):
        t = self.store.create(
            {"text": "New", "label": "X", "area": "home", "prio": 2},
            today=TODAY,
        )
        self.assertEqual(t["id"], "1016")
        self.assertEqual(t["created"], "2026-12-04")
        self.assertEqual(t["status"], "open")
        self.assertEqual(self.store.tasks()[-1]["id"], "1016")

    def test_create_rejects_bad_input(self):
        for bad in (
            {"text": "", "label": "X", "area": "home"},
            {"text": "a", "label": "X", "area": "nope"},
            {"text": "a", "label": "X", "area": "home", "prio": 9},
            {"text": "a", "label": "X", "area": "home", "due": "2026-13-01"},
            {
                "text": "a",
                "label": "X",
                "area": "home",
                "link": "javascript:alert(1)",
            },
            {"text": "a", "label": "X", "area": "home", "id": "999"},
        ):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                self.store.create(bad, today=TODAY)

    def test_done_sets_and_reopen_clears_closed(self):
        t = self.store.update("1001", {"status": "done"}, today=TODAY)
        self.assertEqual(t["closed"], "2026-12-04")
        t = self.store.update("1001", {"status": "open"}, today=TODAY)
        self.assertNotIn("closed", t)

    def test_update_keeps_closed_date_when_status_unchanged(self):
        t = self.store.update("1014", {"note": "edited"}, today=TODAY)
        self.assertEqual(t["closed"], "2026-12-03")

    def test_update_unknown_id(self):
        with self.assertRaises(KeyError):
            self.store.update("nope", {"status": "done"})

    def test_empty_value_removes_optional_field(self):
        t = self.store.update("1001", {"due": ""}, today=TODAY)
        self.assertNotIn("due", t)

    def test_one_change_is_one_line_diff(self):
        before = self.store.tasks_path.read_text(encoding="utf-8").splitlines()
        self.store.update("1005", {"status": "waiting"}, today=TODAY)
        after = self.store.tasks_path.read_text(encoding="utf-8").splitlines()
        changed = [
            i
            for i, (a, b) in enumerate(zip(before, after, strict=True))
            if a != b
        ]
        self.assertEqual(len(before), len(after))
        self.assertEqual(len(changed), 1)

    def test_file_keeps_canonical_key_order(self):
        self.store.update("1003", {"note": "n", "prio": 2}, today=TODAY)
        line = next(
            ln
            for ln in self.store.tasks_path.read_text(
                encoding="utf-8"
            ).splitlines()
            if '"1003"' in ln
        )
        self.assertEqual(
            list(json.loads(line)), list(normalize(json.loads(line)))
        )

    def test_duplicate_ids_are_reported(self):
        with self.store.tasks_path.open("a", encoding="utf-8") as f:
            f.write(
                self.store.tasks_path.read_text(encoding="utf-8").splitlines()[
                    0
                ]
                + "\n"
            )
        self.assertTrue(any("duplicate" in p for p in self.store.problems()))

    def test_done_without_closed_is_invalid(self):
        self.assertTrue(
            task_errors(
                {
                    "id": "1",
                    "prio": 1,
                    "label": "X",
                    "area": "a",
                    "status": "done",
                    "text": "t",
                },
                {"a"},
            )
        )


if __name__ == "__main__":
    unittest.main()

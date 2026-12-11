import datetime as dt
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from task_trail.backends import JsonBackend, SqliteBackend
from task_trail.model import area_key, normalize, task_errors
from task_trail.store import Store, ValidationError

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "sample" / "data"
TODAY = dt.date(2026, 12, 7)


class StoreCases:
    """Behaviour every backend must share. Subclasses set up ``self.store``."""

    def make_store(self, tmp: Path) -> Store:
        raise NotImplementedError

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.store = self.make_store(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def task(self, tid):
        return next(t for t in self.store.tasks() if t["id"] == tid)

    def test_sample_is_valid(self):
        self.assertEqual(self.store.problems(), [])

    def test_create_with_parent_and_without_area(self):
        t = self.store.create(
            {"text": "Sub", "parent": "1003", "prio": 2}, today=TODAY
        )
        self.assertEqual(t["parent"], "1003")
        self.assertNotIn("area", t)
        self.assertEqual(t["created"], "2026-12-07")
        self.assertEqual(self.task(t["id"])["parent"], "1003")

    def test_create_rejects_bad_input(self):
        bad = (
            {"text": ""},
            {"text": "a", "area": "nope"},
            {"text": "a", "prio": -1},
            {"text": "a", "prio": 1000},
            {"text": "a", "prio": "2"},
            {"text": "a", "due": "2026-13-01"},
            {"text": "a", "parent": "9999"},
            {"text": "a", "label": "OLD"},
            {"text": "a", "id": "1"},
            {"text": "a", "status": "waiting"},
        )
        for fields in bad:
            with (
                self.subTest(fields=fields),
                self.assertRaises(ValidationError),
            ):
                self.store.create(fields, today=TODAY)

    def test_any_priority_up_to_999(self):
        self.assertEqual(self.store.update("1005", {"prio": 42})["prio"], 42)

    def test_in_progress_status(self):
        self.assertEqual(
            self.store.update("1005", {"status": "in_progress"})["status"],
            "in_progress",
        )

    def test_done_is_final(self):
        self.store.update("1005", {"status": "done"}, today=TODAY)
        for change in ({"status": "open"}, {"prio": 1}, {"text": "x"}):
            with (
                self.subTest(change=change),
                self.assertRaises(ValidationError),
            ):
                self.store.update("1005", change)
        with self.assertRaises(ValidationError):
            self.store.add_log("1005", "comment", "late note")

    def test_undo_done_within_the_time(self):
        before = self.store.tasks()
        self.store.update_many(["1005", "1007"], {"status": "done"})
        self.assertEqual(set(self.store.undo_left()), {"1005", "1007"})
        self.store.undo_done("1005")
        self.store.undo_done("1007")
        self.assertEqual(self.store.tasks(), before)  # same place, same data
        with self.assertRaises(ValidationError):
            self.store.undo_done("1005")  # nothing left to undo

    def test_undo_keeps_the_solution(self):
        self.store.add_log("1005", "solution", "Done it.", close=True)
        t = self.store.undo_done("1005")
        self.assertEqual(t["status"], "open")
        self.assertEqual(t["log"][-1]["text"], "Done it.")

    def test_undo_is_refused_after_the_time(self):
        now = [1000.0]
        self.store.clock = lambda: now[0]
        self.store.update("1005", {"status": "done"})
        now[0] += 61
        self.assertEqual(self.store.undo_left(), {})
        with self.assertRaises(ValidationError):
            self.store.undo_done("1005")
        with self.assertRaises(ValidationError):
            self.store.undo_done("1018")  # done long ago

    def test_reopen_as_new(self):
        new = self.store.reopen_as_new("1018", "Reaberta da 1018.", TODAY)
        old = self.task("1018")
        self.assertEqual(old["status"], "done")
        self.assertEqual(new["status"], "open")
        self.assertEqual(new["text"], old["text"])
        self.assertEqual(new["log"][0]["text"], "Reaberta da 1018.")
        self.assertEqual(new["parent"], "1001")  # parent still active
        with self.assertRaises(ValidationError):
            self.store.reopen_as_new("1005")  # not done

    def test_solution_can_close_the_task(self):
        t = self.store.add_log(
            "1005", "solution", " Replied. ", close=True, today=TODAY
        )
        self.assertEqual(t["status"], "done")
        self.assertEqual(t["closed"], "2026-12-07")
        self.assertEqual(t["log"][-1]["text"], "Replied.")
        with self.assertRaises(ValidationError):
            self.store.add_log("1007", "comment", "x", close=True)

    def test_comment_keeps_task_open(self):
        t = self.store.add_log("1005", "comment", "Asked", today=TODAY)
        self.assertEqual(t["status"], "open")
        self.assertEqual(self.task("1005")["log"][-1]["text"], "Asked")

    def test_bad_log_entries(self):
        for kind, text in (("note", "x"), ("comment", "  ")):
            with self.subTest(kind=kind), self.assertRaises(ValidationError):
                self.store.add_log("1005", kind, text)

    def test_parent_rules(self):
        with self.assertRaises(ValidationError):
            self.store.update("1003", {"parent": "1004"})  # loop
        with self.assertRaises(ValidationError):
            self.store.update("1003", {"parent": "1003"})
        self.assertEqual(
            self.store.update("1005", {"parent": "1003"})["parent"], "1003"
        )
        self.assertNotIn("parent", self.store.update("1005", {"parent": ""}))

    def test_update_many_all_or_nothing(self):
        before = json.dumps(self.store.snapshot(), sort_keys=True)
        with self.assertRaises(KeyError):
            self.store.update_many(["1005", "nope"], {"prio": 1})
        with self.assertRaises(ValidationError):
            self.store.update_many(["1005", "1018"], {"prio": 1})  # 1018 done
        self.assertEqual(json.dumps(self.store.snapshot(), sort_keys=True),
                         before)  # fmt: skip
        changed = self.store.update_many(["1005", "1007"], {"prio": 9})
        self.assertEqual([t["prio"] for t in changed], [9, 9])

    def test_compact_priorities(self):
        self.store.update_many(["1005", "1006"], {"prio": 12})
        self.store.update("1008", {"prio": 9})
        before = {t["id"]: t["prio"] for t in self.store.tasks()}
        changed = self.store.compact_priorities()
        after = {t["id"]: t["prio"] for t in self.store.tasks()}
        active = {
            t["prio"] for t in self.store.tasks() if t["status"] != "done"
        }
        self.assertEqual(sorted(active - {0}), list(range(1, len(active))))
        self.assertTrue(changed)
        for t in self.store.tasks():  # order kept, done untouched, 0 stays 0
            if t["status"] == "done" or before[t["id"]] == 0:
                self.assertEqual(after[t["id"]], before[t["id"]])
        self.assertLess(after["1008"], after["1005"])
        self.assertEqual(self.store.compact_priorities(), [])

    def test_restore_point_round_trip(self):
        before = self.store.snapshot()
        point = self.store.create_restore_point("test")
        self.assertEqual(point["note"], "test")
        self.store.update_many(["1005", "1007"], {"status": "done"})
        self.store.create({"text": "after the point"})
        safety = self.store.restore(point["name"])
        after = self.store.snapshot()
        self.assertEqual(after["tasks"], before["tasks"])
        self.assertEqual(self.store.undo_left(), {})
        names = [p["name"] for p in self.store.restore_points()]
        self.assertIn(point["name"], names)
        self.assertIn(safety["name"], names)  # the state before restoring
        self.store.restore(safety["name"])  # a restore can be undone
        self.assertEqual(len(self.store.tasks()), len(before["tasks"]) + 1)

    def test_restore_unknown_point(self):
        for name in ("nope", "../json", ""):
            with self.subTest(name=name), self.assertRaises(KeyError):
                self.store.restore(name)

    def test_add_area_and_use_it(self):
        a = self.store.add_area("  Família & casa ")
        self.assertEqual(a, {"key": "familia-casa", "name": "Família & casa"})
        self.assertEqual(self.store.add_area("família & CASA"), a)  # reused
        self.store.update_many(["1005", "1007"], {"area": a["key"]})
        self.assertEqual(self.task("1007")["area"], "familia-casa")
        with self.assertRaises(ValidationError):
            self.store.add_area("   ")


class JsonStoreTest(StoreCases, unittest.TestCase):
    def make_store(self, tmp):
        shutil.copytree(SAMPLE, tmp / "json")
        return Store(JsonBackend(tmp / "json"))

    def lines(self, name):
        path = self.tmp / "json" / name
        return path.read_text("utf-8").splitlines() if path.exists() else []

    def test_done_moves_to_year_file(self):
        self.store.update("1005", {"status": "done"}, today=TODAY)
        self.assertFalse(
            any('"id": "1005"' in x for x in self.lines("tasks.jsonl"))
        )
        last = json.loads(self.lines("done/2026.jsonl")[-1])
        self.assertEqual(last["id"], "1005")

    def test_one_change_is_one_line(self):
        before = self.lines("tasks.jsonl")
        self.store.update("1005", {"status": "in_progress"})
        after = self.lines("tasks.jsonl")
        self.assertEqual(len(before), len(after))
        diff = [a != b for a, b in zip(before, after, strict=True)]
        self.assertEqual(sum(diff), 1)

    def test_done_line_in_tasks_file_moves_on_next_save(self):
        line = {"id": "2000", "prio": 1, "status": "done", "text": "old",
                "closed": "2025-05-01"}  # fmt: skip
        path = self.tmp / "json" / "tasks.jsonl"
        path.write_text(
            path.read_text("utf-8") + json.dumps(line) + "\n", "utf-8"
        )
        self.assertTrue(self.store.warnings())
        self.store.update("1005", {"prio": 3})
        self.assertTrue(
            any('"2000"' in x for x in self.lines("done/2025.jsonl"))
        )
        self.assertFalse(self.store.warnings())


class SqliteStoreTest(StoreCases, unittest.TestCase):
    def make_store(self, tmp):
        backend = SqliteBackend(tmp / "test.db")
        self.assertTrue(backend.created)
        demo = JsonBackend(SAMPLE).load()
        backend.save(demo, {t["id"] for t in demo.tasks})
        return Store(backend)

    def test_same_data_as_json(self):
        demo = JsonBackend(SAMPLE).load()
        by_id = {t["id"]: t for t in self.store.tasks()}
        for t in demo.tasks:
            self.assertEqual(by_id[t["id"]], normalize(t))
        self.assertEqual(self.store.load().areas, demo.areas)

    def test_reopening_the_file_keeps_changes(self):
        self.store.add_log("1005", "comment", "kept", today=TODAY)
        again = Store(SqliteBackend(self.tmp / "test.db"))
        self.assertFalse(again.backend.created)
        t = next(x for x in again.tasks() if x["id"] == "1005")
        self.assertEqual(t["log"][-1]["text"], "kept")

    def test_new_database_is_empty(self):
        empty = Store(SqliteBackend(self.tmp / "empty.db"))
        self.assertEqual(empty.tasks(), [])
        self.assertEqual(empty.create({"text": "first"})["id"], "1001")


class ModelTest(unittest.TestCase):
    def test_area_keys(self):
        key = area_key("Finanças & impostos", set())
        self.assertEqual(key, "financas-impostos")
        self.assertEqual(area_key("Home", {"home"}), "home-2")
        self.assertEqual(area_key("!!!", set()), "area")

    def test_done_needs_closed(self):
        t = {"id": "1", "prio": 1, "status": "done", "text": "t"}
        self.assertTrue(task_errors(t, set()))


if __name__ == "__main__":
    unittest.main()

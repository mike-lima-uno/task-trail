import importlib.util
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SQL = ROOT / "sql-reference"
_spec = importlib.util.spec_from_file_location("build_db", SQL / "build_db.py")
build_db = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_db)


class SqlReferenceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.db"

    def tearDown(self):
        self.tmp.cleanup()

    def sample_task_count(self):
        text = (ROOT / "sample-data" / "tasks.jsonl").read_text("utf-8")
        return sum(1 for line in text.splitlines() if line.strip())

    def test_populate_files_match_sample_data(self):
        expected = build_db.populate_statements(ROOT / "sample-data")
        header = "-- Generated from sample-data by build_db.py.\n"
        for name, sql in expected.items():
            with self.subTest(file=name):
                actual = (SQL / "populate" / name).read_text("utf-8")
                self.assertEqual(actual, header + sql)

    def test_build_from_populate_files(self):
        self.assertEqual(build_db.build(self.db), self.sample_task_count())

    def test_build_from_data_folder(self):
        count = build_db.build(self.db, ROOT / "sample-data")
        self.assertEqual(count, self.sample_task_count())
        con = sqlite3.connect(self.db)
        row = con.execute(
            "SELECT link_text, closed FROM tasks WHERE id = '1003'"
        ).fetchone()
        con.close()
        first = json.loads(
            (ROOT / "sample-data" / "tasks.jsonl")
            .read_text("utf-8")
            .splitlines()[2]
        )
        self.assertEqual(row, (first.get("linkText"), first.get("closed")))

    def test_every_reference_query_runs(self):
        build_db.build(self.db)
        con = sqlite3.connect(self.db)
        con.execute("PRAGMA foreign_keys = ON")
        try:
            for path in sorted((SQL / "queries").glob("*.sql")):
                with self.subTest(query=path.name):
                    con.execute(path.read_text("utf-8")).fetchall()
        finally:
            con.close()

    def test_constraints_reject_bad_rows(self):
        build_db.build(self.db)
        con = sqlite3.connect(self.db)
        con.execute("PRAGMA foreign_keys = ON")
        bad = [
            "UPDATE tasks SET status = 'nonsense' WHERE id = '1001'",
            "UPDATE tasks SET status = 'done', closed = NULL "
            "WHERE id = '1001'",
            "UPDATE tasks SET area = 'nope' WHERE id = '1001'",
            "UPDATE tasks SET due = '2026-13-01' WHERE id = '1001'",
        ]
        try:
            for sql in bad:
                with (
                    self.subTest(sql=sql),
                    self.assertRaises(sqlite3.IntegrityError),
                ):
                    con.execute(sql)
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()

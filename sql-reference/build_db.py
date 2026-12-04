"""Build an optional SQLite copy of a Task Trail data folder.

Task Trail itself runs on ``tasks.jsonl``. This script is a reference for
people who prefer SQL. It runs every file in ``schema/``, then fills the
database either from the static files in ``populate/`` (the demo data) or
straight from a data folder.

Examples::

    python sql-reference/build_db.py                     # demo data
    python sql-reference/build_db.py --data data --db my.db --force
    python sql-reference/build_db.py --write-populate    # refresh populate/
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TASK_COLUMNS = {
    "id": "id", "prio": "prio", "label": "label", "area": "area",
    "status": "status", "text": "text", "due": "due", "dueNote": "due_note",
    "ref": "ref", "link": "link", "linkText": "link_text", "note": "note",
    "created": "created", "closed": "closed",
}  # fmt: skip


def sql_literal(value: object) -> str:
    """Return ``value`` as an SQL literal (strings quoted, None as NULL)."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return str(int(value))
    if isinstance(value, int | float):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def _insert(table: str, columns: list[str], rows: list[list]) -> str:
    """Build one multi-row INSERT statement."""
    values = ",\n".join(
        "    (" + ", ".join(sql_literal(v) for v in row) + ")" for row in rows
    )
    return f"INSERT INTO {table} ({', '.join(columns)})\nVALUES\n{values};\n"


def _read_json(path: Path, default: object) -> object:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def populate_statements(data_dir: Path) -> dict[str, str]:
    """Return ``{file name: INSERT statement}`` for one data folder."""
    areas = _read_json(data_dir / "areas.json", {"areas": []})["areas"]
    settings = _read_json(data_dir / "settings.json", {})
    someday = _read_json(data_dir / "someday.json", {"groups": []})
    tasks = [
        json.loads(line)
        for line in (data_dir / "tasks.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    if someday.get("title"):
        settings = {**settings, "someday_title": someday["title"]}

    out = {
        "01_insert_areas.sql": _insert(
            "areas",
            ["key", "name", "position"],
            [[a["key"], a["name"], n] for n, a in enumerate(areas, 1)],
        ),
        "02_insert_settings.sql": _insert(
            "settings",
            ["key", "value"],
            [[k, str(v)] for k, v in settings.items()],
        ),
        "03_insert_tasks.sql": _insert(
            "tasks",
            [*TASK_COLUMNS.values(), "position"],
            [
                [t.get(k) for k in TASK_COLUMNS] + [n]
                for n, t in enumerate(tasks, 1)
            ],
        ),
    }
    groups = someday.get("groups", [])
    if groups:
        out["04_insert_someday_groups.sql"] = _insert(
            "someday_groups",
            ["id", "name", "position"],
            [[n, g["group"], n] for n, g in enumerate(groups, 1)],
        )
        out["05_insert_someday_items.sql"] = _insert(
            "someday_items",
            ["group_id", "text", "position"],
            [
                [n, item, m]
                for n, g in enumerate(groups, 1)
                for m, item in enumerate(g["items"], 1)
            ],
        )
    return {name: sql for name, sql in out.items() if "VALUES\n;" not in sql}


def build(db_path: Path, data_dir: Path | None = None) -> int:
    """Create ``db_path`` and fill it; return the number of tasks."""
    con = sqlite3.connect(db_path)
    try:
        con.execute("PRAGMA foreign_keys = ON")
        for sql_file in sorted((HERE / "schema").glob("*.sql")):
            con.executescript(sql_file.read_text(encoding="utf-8"))
        if data_dir is None:
            scripts = [
                f.read_text(encoding="utf-8")
                for f in sorted((HERE / "populate").glob("*.sql"))
            ]
        else:
            scripts = list(populate_statements(data_dir).values())
        for script in scripts:
            con.executescript(script)
        con.commit()
        return con.execute("SELECT count(*) FROM tasks").fetchone()[0]
    finally:
        con.close()


def main(argv: list[str] | None = None) -> int:
    """Command line entry point."""
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--db", type=Path, default=Path("tasktrail.db"))
    p.add_argument(
        "--data", type=Path, help="load this data folder instead of the demo"
    )
    p.add_argument("--force", action="store_true", help="replace --db")
    p.add_argument(
        "--write-populate",
        action="store_true",
        help="regenerate populate/ from sample-data and exit",
    )
    args = p.parse_args(argv)

    if args.write_populate:
        for name, sql in populate_statements(ROOT / "sample-data").items():
            header = "-- Generated from sample-data by build_db.py.\n"
            (HERE / "populate" / name).write_text(
                header + sql, encoding="utf-8", newline="\n"
            )
            print(f"wrote populate/{name}")
        return 0

    if args.db.exists():
        if not args.force:
            print(f"{args.db} exists. Use --force to replace it.")
            return 1
        args.db.unlink()
    count = build(args.db, args.data)
    print(f"{args.db}: {count} tasks")
    return 0


if __name__ == "__main__":
    sys.exit(main())

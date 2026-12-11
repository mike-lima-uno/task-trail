"""Where the data is kept: JSON Lines files (default) or an SQLite database.

Both backends load everything into a :class:`~task_trail.model.Data` object
and save it back; the rules live in :mod:`task_trail.store`, not here.
"""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from .model import Data, ValidationError, normalize

SCHEMA_DIR = (
    Path(__file__).resolve().parent.parent / "reference" / "sqlite" / "schema"
)
DEFAULT_SETTINGS = {"title": "Task Trail", "lang": "en"}


def _write_text(path: Path, text: str) -> None:
    """Write ``text`` atomically; skip the write when nothing changed."""
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tt-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, path)  # never a half-written file
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


class JsonBackend:
    """``tasks.jsonl`` for active tasks, ``done/<year>.jsonl`` for done ones.

    Also ``areas.json`` and ``settings.json`` in the same folder.
    """

    def __init__(self, folder: str | os.PathLike):
        """Use ``folder`` (for example ``data/json``)."""
        self.dir = Path(folder)
        self.tasks_path = self.dir / "tasks.jsonl"
        self.done_dir = self.dir / "done"

    def describe(self) -> str:
        """Short text for the console."""
        return f"JSON files in {self.dir}"

    @staticmethod
    def _read_jsonl(path: Path) -> list[dict]:
        if not path.exists():
            return []
        out = []
        for n, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), 1
        ):
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValidationError(
                        f"{path.name} line {n}: {exc.msg}"
                    ) from exc
        return out

    def _done_files(self) -> list[Path]:
        if not self.done_dir.is_dir():
            return []
        return sorted(self.done_dir.glob("*.jsonl"))

    def _read_json(self, name: str, default: dict) -> dict:
        path = self.dir / name
        if not path.exists():
            return default
        return json.loads(path.read_text(encoding="utf-8"))

    def load(self) -> Data:
        """Read every file of the folder."""
        tasks = self._read_jsonl(self.tasks_path)
        for path in self._done_files():
            tasks += self._read_jsonl(path)
        return Data(
            tasks=tasks,
            areas=self._read_json("areas.json", {"areas": []})["areas"],
            settings={
                **DEFAULT_SETTINGS,
                **self._read_json("settings.json", {}),
            },
        )

    def misplaced(self) -> list[str]:
        """Ids of done tasks still sitting in tasks.jsonl."""
        return [
            str(t.get("id"))
            for t in self._read_jsonl(self.tasks_path)
            if t.get("status") == "done"
        ]

    def save(self, data: Data, changed: set[str]) -> None:
        """Write the files whose content changed (``changed`` is a hint)."""
        lines = {
            str(t["id"]): json.dumps(normalize(t), ensure_ascii=False) + "\n"
            for t in data.tasks
        }
        active = [t for t in data.tasks if t["status"] != "done"]
        _write_text(self.tasks_path, "".join(lines[t["id"]] for t in active))
        by_year: dict[str, list[str]] = {}
        for t in data.tasks:
            if t["status"] == "done":
                by_year.setdefault(t["closed"][:4], []).append(lines[t["id"]])
        for year in sorted(
            set(by_year) | {p.stem for p in self._done_files()}
        ):
            path = self.done_dir / f"{year}.jsonl"
            if year in by_year:
                _write_text(path, "".join(by_year[year]))
            elif path.exists():
                path.unlink()  # its last task moved out
        areas = json.dumps({"areas": data.areas}, ensure_ascii=False, indent=2)
        if data.areas or (self.dir / "areas.json").exists():
            _write_text(self.dir / "areas.json", areas + "\n")


class SqliteBackend:
    """One SQLite file; the schema comes from ``reference/sqlite/schema``."""

    def __init__(self, path: str | os.PathLike):
        """Open ``path``, creating an empty database when it is missing."""
        self.path = Path(path)
        self.created = not self.path.exists()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # "with con" only commits; closing() also closes the file, which
        # Windows needs before the database can be moved or deleted.
        with closing(self._connect()) as con, con:
            for sql_file in sorted(SCHEMA_DIR.glob("*.sql")):
                con.executescript(sql_file.read_text(encoding="utf-8"))

    def describe(self) -> str:
        """Short text for the console."""
        return f"SQLite database {self.path}"

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        return con

    def load(self) -> Data:
        """Read all rows into memory."""
        con = self._connect()
        try:
            logs: dict[str, list[dict]] = {}
            for r in con.execute(
                "SELECT task_id, date, kind, text FROM task_log "
                "ORDER BY task_id, position"
            ):
                logs.setdefault(r["task_id"], []).append(
                    {"date": r["date"], "kind": r["kind"], "text": r["text"]}
                )
            tasks = []
            for r in con.execute("SELECT * FROM tasks ORDER BY position"):
                t = {k: r[k] for k in r.keys() if k != "position"}
                t["log"] = logs.get(r["id"], [])
                tasks.append(normalize(t))
            areas = [
                {"key": r["key"], "name": r["name"]}
                for r in con.execute(
                    "SELECT key, name FROM areas ORDER BY position"
                )
            ]
            settings = dict(con.execute("SELECT key, value FROM settings"))
        finally:
            con.close()
        return Data(tasks, areas, {**DEFAULT_SETTINGS, **settings})

    def misplaced(self) -> list[str]:
        """SQLite keeps all tasks in one table, so nothing is misplaced."""
        return []

    def save(self, data: Data, changed: set[str]) -> None:
        """Upsert the changed tasks (and all areas) in one transaction."""
        con = self._connect()
        try:
            with con:
                for n, a in enumerate(data.areas, 1):
                    con.execute(
                        "INSERT INTO areas (key, name, position) "
                        "VALUES (?, ?, ?) ON CONFLICT (key) DO UPDATE SET "
                        "name = excluded.name, position = excluded.position",
                        (a["key"], a["name"], n),
                    )
                for k, v in data.settings.items():
                    con.execute(
                        "INSERT OR REPLACE INTO settings (key, value) "
                        "VALUES (?, ?)",
                        (k, str(v)),
                    )
                pos = {t["id"]: n for n, t in enumerate(data.tasks, 1)}
                # Parents first, so the foreign key is always satisfied.
                for t in sorted(
                    (t for t in data.tasks if t["id"] in changed),
                    key=lambda t: _depth(t, data.tasks),
                ):
                    con.execute(
                        "INSERT INTO tasks (id, prio, area, status, text, "
                        "due, parent, created, closed, position) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
                        "ON CONFLICT (id) DO UPDATE SET prio = excluded.prio, "
                        "area = excluded.area, status = excluded.status, "
                        "text = excluded.text, due = excluded.due, "
                        "parent = excluded.parent, closed = excluded.closed, "
                        "position = excluded.position",
                        (
                            t["id"],
                            t["prio"],
                            t.get("area"),
                            t["status"],
                            t["text"],
                            t.get("due"),
                            t.get("parent"),
                            t.get("created"),
                            t.get("closed"),
                            pos[t["id"]],
                        ),
                    )
                    con.execute(
                        "DELETE FROM task_log WHERE task_id = ?", (t["id"],)
                    )
                    con.executemany(
                        "INSERT INTO task_log (task_id, position, date, kind, "
                        "text) VALUES (?, ?, ?, ?, ?)",
                        [
                            (t["id"], n, e["date"], e["kind"], e["text"])
                            for n, e in enumerate(t.get("log", []), 1)
                        ],
                    )
        finally:
            con.close()


def _depth(task: dict, tasks: list[dict]) -> int:
    parent = {t["id"]: t.get("parent") for t in tasks}
    depth, node = 0, task.get("parent")
    while node and depth < len(tasks):
        depth, node = depth + 1, parent.get(node)
    return depth

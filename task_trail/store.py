"""File-backed task store.

Tasks live in ``tasks.jsonl``: one JSON object per line, keys in a fixed
order, so every change shows up as a one-line diff in Git.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import tempfile
import threading
from pathlib import Path
from typing import Any

STATUSES = ("open", "waiting", "review", "done")
PRIORITIES = (0, 1, 2, 3, 4)  # 1 = most urgent, 0 = no priority set
FIELD_ORDER = (
    "id",
    "prio",
    "label",
    "area",
    "status",
    "text",
    "due",
    "dueNote",
    "ref",
    "link",
    "linkText",
    "note",
    "created",
    "closed",
)
EDITABLE = frozenset(FIELD_ORDER) - {"id", "created", "closed"}
REQUIRED = ("id", "prio", "label", "area", "status", "text")
MAX_TEXT = 2000
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ValidationError(ValueError):
    """Raised when a task or an update does not pass validation."""


def _is_date(value: Any) -> bool:
    if not isinstance(value, str) or not _DATE.match(value):
        return False
    try:
        dt.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def normalize(task: dict) -> dict:
    """Return the task with canonical key order and empty fields dropped."""
    out = {k: task[k] for k in FIELD_ORDER if task.get(k) not in (None, "")}
    if "id" in out:
        out["id"] = str(out["id"])
    if "ref" in out:
        out["ref"] = str(out["ref"])
    return out


def task_errors(task: dict, area_keys: set[str]) -> list[str]:
    """List everything wrong with a single task (empty list = valid)."""
    errors = [
        f"missing field '{f}'" for f in REQUIRED if task.get(f) in (None, "")
    ]
    unknown = set(task) - set(FIELD_ORDER)
    if unknown:
        errors.append(f"unknown field(s): {', '.join(sorted(unknown))}")
    if "prio" in task and (
        isinstance(task["prio"], bool) or task["prio"] not in PRIORITIES
    ):
        errors.append(f"prio must be one of {PRIORITIES}")
    if "status" in task and task["status"] not in STATUSES:
        errors.append(f"status must be one of {STATUSES}")
    if "area" in task and area_keys and task["area"] not in area_keys:
        errors.append(f"unknown area '{task['area']}'")
    for key in ("label", "text", "dueNote", "linkText", "note"):
        if key in task and not isinstance(task[key], str):
            errors.append(f"{key} must be a string")
    if isinstance(task.get("text"), str) and len(task["text"]) > MAX_TEXT:
        errors.append(f"text longer than {MAX_TEXT} characters")
    for key in ("due", "created", "closed"):
        if key in task and not _is_date(task[key]):
            errors.append(f"{key} must be a date YYYY-MM-DD")
    if "link" in task and not (
        isinstance(task["link"], str) and re.match(r"^https?://", task["link"])
    ):
        errors.append("link must start with http:// or https://")
    if task.get("status") == "done" and "closed" not in task:
        errors.append("done task needs a 'closed' date")
    return errors


class Store:
    """Read and write one data directory (thread-safe in one process)."""

    def __init__(self, data_dir: str | os.PathLike):
        """Use ``data_dir`` as the folder holding ``tasks.jsonl``."""
        self.dir = Path(data_dir)
        self.tasks_path = self.dir / "tasks.jsonl"
        self._lock = threading.Lock()

    # ---------- reading ----------
    def _read_json(self, name: str, default: Any) -> Any:
        path = self.dir / name
        if not path.exists():
            return default
        with path.open(encoding="utf-8") as f:
            return json.load(f)

    def areas(self) -> list[dict]:
        """Return the areas defined in ``areas.json``."""
        return self._read_json("areas.json", {"areas": []}).get("areas", [])

    def settings(self) -> dict:
        """Return ``settings.json`` (title, language)."""
        return self._read_json("settings.json", {})

    def someday(self) -> dict:
        """Return the someday / maybe lists from ``someday.json``."""
        return self._read_json("someday.json", {"groups": []})

    def tasks(self) -> list[dict]:
        """Return all tasks in file order."""
        if not self.tasks_path.exists():
            return []
        out = []
        with self.tasks_path.open(encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                if line.strip():
                    try:
                        out.append(json.loads(line))
                    except json.JSONDecodeError as exc:
                        raise ValidationError(
                            f"tasks.jsonl line {n}: {exc.msg}"
                        ) from exc
        return out

    def snapshot(self) -> dict:
        """Return everything the app needs in one dictionary."""
        return {
            "settings": self.settings(),
            "areas": self.areas(),
            "tasks": self.tasks(),
            "someday": self.someday(),
        }

    # ---------- validation ----------
    def problems(self) -> list[str]:
        """Validate the data directory and list human-readable problems."""
        try:
            tasks = self.tasks()
        except ValidationError as exc:
            return [str(exc)]
        keys = {a["key"] for a in self.areas()}
        problems, seen = [], set()
        for t in tasks:
            tid = str(t.get("id", "?"))
            if tid in seen:
                problems.append(f"{tid}: duplicate id")
            seen.add(tid)
            problems += [f"{tid}: {e}" for e in task_errors(t, keys)]
        return problems

    def warnings(self) -> list[str]:
        """List non-errors worth a look, e.g. refs to tasks kept elsewhere."""
        try:
            tasks = self.tasks()
        except ValidationError:
            return []
        ids = {str(t.get("id")) for t in tasks}
        return [
            f"{t['id']}: ref '{t['ref']}' is not in this file"
            for t in tasks
            if t.get("ref") and str(t["ref"]) not in ids
        ]

    # ---------- writing ----------
    def _write(self, tasks: list[dict]) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(
            dir=self.dir, prefix=".tasks-", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
                for t in tasks:
                    f.write(
                        json.dumps(normalize(t), ensure_ascii=False) + "\n"
                    )
            os.replace(
                tmp, self.tasks_path
            )  # atomic: never a half-written file
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise

    @staticmethod
    def _next_id(tasks: list[dict]) -> str:
        numeric = [
            int(t["id"]) for t in tasks if str(t.get("id", "")).isdigit()
        ]
        return str(max(numeric, default=1000) + 1)

    @staticmethod
    def _clean(fields: dict) -> dict:
        bad = set(fields) - EDITABLE
        if bad:
            raise ValidationError(
                f"field(s) not editable: {', '.join(sorted(bad))}"
            )
        out = {}
        for k, v in fields.items():
            out[k] = v.strip() if isinstance(v, str) else v
        return out

    @staticmethod
    def _apply_status(task: dict, today: str) -> None:
        if task.get("status") == "done":
            task.setdefault("closed", today)
        else:
            task.pop("closed", None)

    def create(self, fields: dict, today: dt.date | None = None) -> dict:
        """Validate and append a new task; return it with its new id."""
        today_s = (today or dt.date.today()).isoformat()
        fields = self._clean(fields)
        with self._lock:
            tasks = self.tasks()
            task = {
                "prio": 0,
                "status": "open",
                **fields,
                "id": self._next_id(tasks),
                "created": today_s,
            }
            self._apply_status(task, today_s)
            task = normalize(task)
            errors = task_errors(task, {a["key"] for a in self.areas()})
            if errors:
                raise ValidationError("; ".join(errors))
            tasks.append(task)
            self._write(tasks)
        return task

    def update(
        self, task_id: str, fields: dict, today: dt.date | None = None
    ) -> dict:
        """Change fields of one task; raise ``KeyError`` if it is missing."""
        today_s = (today or dt.date.today()).isoformat()
        fields = self._clean(fields)
        task_id = str(task_id)
        with self._lock:
            tasks = self.tasks()
            i = next(
                (
                    n
                    for n, t in enumerate(tasks)
                    if str(t.get("id")) == task_id
                ),
                None,
            )
            if i is None:
                raise KeyError(task_id)
            t = tasks[i]
            new = {**t, **fields}
            for k, v in fields.items():
                if v in (None, ""):
                    new.pop(k, None)
            if "status" in fields and fields["status"] != t.get("status"):
                new.pop("closed", None)
            self._apply_status(new, today_s)
            new = normalize(new)
            errors = task_errors(new, {a["key"] for a in self.areas()})
            if errors:
                raise ValidationError("; ".join(errors))
            tasks[i] = new
            self._write(tasks)
        return new


def init_data_dir(data_dir: Path, sample_dir: Path) -> bool:
    """Copy the sample data into ``data_dir`` if it has no tasks yet."""
    if (data_dir / "tasks.jsonl").exists():
        return False
    data_dir.mkdir(parents=True, exist_ok=True)
    for src in sample_dir.iterdir():
        if src.is_file() and not (data_dir / src.name).exists():
            shutil.copy2(src, data_dir / src.name)
    return True

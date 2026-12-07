"""The operations the app offers, on top of a JSON or SQLite backend.

Every operation loads the data, applies the change in memory, validates the
result and only then saves it, so an invalid change never reaches the disk.
"""

from __future__ import annotations

import datetime as dt
import threading
import time
from pathlib import Path

from . import restore
from .backends import JsonBackend, SqliteBackend
from .model import (
    EDITABLE,
    MAX_PRIO,
    Data,
    ValidationError,
    area_key,
    log_errors,
    normalize,
    parent_cycle,
    task_errors,
)

Backend = JsonBackend | SqliteBackend
UNDO_SECONDS = 60  # a task just marked done can be taken back this long


class Store:
    """Read and change one backend (thread-safe in one process)."""

    def __init__(self, backend: Backend, restore_dir: Path | None = None):
        """Work on ``backend``; restore points go to ``restore_dir``.

        By default that is ``restore/`` next to the data, for example
        ``data/restore`` for ``data/json`` and ``data/sqlite``.
        """
        self.backend = backend
        base = (
            backend.dir
            if isinstance(backend, JsonBackend)
            else backend.path.parent
        )
        self.restore_dir = restore_dir or base.parent / "restore"
        self._lock = threading.Lock()
        # id -> (when it was closed, the task before, its position before)
        self._recent: dict[str, tuple[float, dict, int]] = {}
        self.clock = time.monotonic

    # ---------- reading ----------
    def load(self) -> Data:
        """Return all data as it is stored now."""
        return self.backend.load()

    def tasks(self) -> list[dict]:
        """Return all tasks, active first."""
        return self.load().tasks

    def snapshot(self) -> dict:
        """Return everything the app needs in one dictionary."""
        d = self.load()
        return {
            "settings": d.settings,
            "areas": d.areas,
            "tasks": d.tasks,
            "undo": self.undo_left(),
        }

    def undo_left(self) -> dict[str, int]:
        """Seconds left to undo each task closed a moment ago."""
        now = self.clock()
        left = {
            tid: int(UNDO_SECONDS - (now - when)) + 1
            for tid, (when, _, _) in self._recent.items()
            if now - when < UNDO_SECONDS
        }
        self._recent = {k: v for k, v in self._recent.items() if k in left}
        return left

    def problems(self) -> list[str]:
        """Validate all data and list human-readable problems."""
        try:
            d = self.load()
        except ValidationError as exc:
            return [str(exc)]
        keys = {a["key"] for a in d.areas}
        ids = {str(t.get("id")) for t in d.tasks}
        problems, seen = [], set()
        for t in d.tasks:
            tid = str(t.get("id", "?"))
            if tid in seen:
                problems.append(f"{tid}: duplicate id")
            seen.add(tid)
            problems += [f"{tid}: {e}" for e in task_errors(t, keys)]
            if t.get("parent") and str(t["parent"]) not in ids:
                problems.append(f"{tid}: parent '{t['parent']}' not found")
        looping = parent_cycle(d.tasks)
        if looping:
            problems.append(f"{looping}: parent chain forms a loop")
        return problems

    def warnings(self) -> list[str]:
        """List things worth a look that are not errors."""
        try:
            return [
                f"{i}: done task is still in tasks.jsonl (moved on next save)"
                for i in self.backend.misplaced()
            ]
        except ValidationError:
            return []

    # ---------- helpers ----------
    @staticmethod
    def _today(today: dt.date | None) -> str:
        return (today or dt.date.today()).isoformat()

    @staticmethod
    def _clean(fields: dict) -> dict:
        bad = set(fields) - EDITABLE
        if bad:
            raise ValidationError(
                f"field(s) not editable: {', '.join(sorted(bad))}"
            )
        return {
            k: v.strip() if isinstance(v, str) else v
            for k, v in fields.items()
        }

    @staticmethod
    def _next_id(tasks: list[dict]) -> str:
        numeric = [int(t["id"]) for t in tasks if str(t["id"]).isdigit()]
        return str(max(numeric, default=1000) + 1)

    @staticmethod
    def _find(d: Data, task_id: str) -> int:
        for n, t in enumerate(d.tasks):
            if str(t["id"]) == str(task_id):
                return n
        raise KeyError(str(task_id))

    @staticmethod
    def _check(d: Data, changed: list[dict]) -> None:
        keys = {a["key"] for a in d.areas}
        ids = {str(t["id"]) for t in d.tasks}
        errors = []
        for t in changed:
            errors += [f"{t['id']}: {e}" for e in task_errors(t, keys)]
            if t.get("parent") and t["parent"] not in ids:
                errors.append(f"{t['id']}: parent '{t['parent']}' not found")
        looping = parent_cycle(d.tasks)
        if looping:
            errors.append(f"{looping}: parent chain forms a loop")
        if errors:
            raise ValidationError("; ".join(errors))

    @staticmethod
    def _apply(task: dict, fields: dict, today: str) -> dict:
        new = {**task, **fields}
        for k, v in fields.items():
            if v in (None, ""):
                new.pop(k, None)
        if new.get("status") == "done":
            new.setdefault("closed", today)
        else:
            new.pop("closed", None)
        return normalize(new)

    def _save(self, d: Data, changed: list[dict]) -> None:
        self._check(d, changed)
        self.backend.save(d, {t["id"] for t in changed})

    # ---------- changing ----------
    def create(self, fields: dict, today: dt.date | None = None) -> dict:
        """Validate and add a new task; return it with its new id."""
        today_s = self._today(today)
        fields = self._clean(fields)
        with self._lock:
            d = self.load()
            task = self._apply(
                {"prio": 0, "status": "open"},
                {**fields, "id": self._next_id(d.tasks), "created": today_s},
                today_s,
            )
            d.tasks.append(task)
            self._save(d, [task])
        return task

    def update_many(
        self, task_ids: list[str], fields: dict, today: dt.date | None = None
    ) -> list[dict]:
        """Apply the same change to several tasks in one save.

        Done tasks cannot be changed. Raises ``KeyError`` for an unknown id
        and ``ValidationError`` for an invalid result; nothing is saved then.
        """
        today_s = self._today(today)
        fields = self._clean(fields)
        ids = list(dict.fromkeys(str(i) for i in task_ids))
        if not ids:
            raise ValidationError("no task ids given")
        with self._lock:
            d = self.load()
            changed, moved, before = [], set(), {}
            for tid in ids:
                n = self._find(d, tid)
                old = d.tasks[n]
                before[tid] = (old, n)
                if old["status"] == "done":
                    raise ValidationError(
                        f"{tid}: a done task cannot be changed; "
                        "reopen it as a new task"
                    )
                new = self._apply(old, fields, today_s)
                d.tasks[n] = new
                changed.append(new)
                if new["status"] == "done":
                    moved.add(tid)
            if moved:  # appended at the end of their done file
                d.tasks = [t for t in d.tasks if t["id"] not in moved] + [
                    t for t in changed if t["id"] in moved
                ]
            self._save(d, changed)
            for tid in moved:
                self._recent[tid] = (self.clock(), *before[tid])
        return changed

    def update(
        self, task_id: str, fields: dict, today: dt.date | None = None
    ) -> dict:
        """Change one task; raise ``KeyError`` if it does not exist."""
        return self.update_many([task_id], fields, today)[0]

    def add_log(
        self,
        task_id: str,
        kind: str,
        text: str,
        close: bool = False,
        today: dt.date | None = None,
    ) -> dict:
        """Add a comment or a solution; ``close`` also marks the task done."""
        today_s = self._today(today)
        entry = {
            "date": today_s,
            "kind": kind,
            "text": text.strip() if isinstance(text, str) else text,
        }
        errors = log_errors([entry])
        if errors:
            raise ValidationError("; ".join(errors))
        if close and kind != "solution":
            raise ValidationError("only a solution can close a task")
        with self._lock:
            d = self.load()
            n = self._find(d, task_id)
            t = d.tasks[n]
            if t["status"] == "done":
                raise ValidationError(f"{task_id}: the task is already done")
            fields = {"status": "done"} if close else {}
            new = self._apply(
                {**t, "log": [*t.get("log", []), entry]}, fields, today_s
            )
            d.tasks[n] = new
            if close:  # moves to the end of its done file
                d.tasks = [x for x in d.tasks if x["id"] != new["id"]] + [new]
            self._save(d, [new])
            if close:
                self._recent[new["id"]] = (self.clock(), t, n)
        return new

    def undo_done(self, task_id: str) -> dict:
        """Take back a task closed less than ``UNDO_SECONDS`` ago.

        The task returns to its status and place before it was closed; its
        comments and solutions stay. After the time is up, done is final.
        """
        task_id = str(task_id)
        with self._lock:
            if task_id not in self.undo_left():
                raise ValidationError(
                    f"{task_id}: too late to undo; reopen it as a new task"
                )
            _, old, position = self._recent.pop(task_id)
            d = self.load()
            current = d.tasks[self._find(d, task_id)]
            back = normalize({**old, "log": current.get("log", [])})
            rest = [t for t in d.tasks if t["id"] != task_id]
            rest.insert(min(position, len(rest)), back)
            d.tasks = rest
            self._save(d, [back])
        return back

    def reopen_as_new(
        self,
        task_id: str,
        note: str | None = None,
        today: dt.date | None = None,
    ) -> dict:
        """Copy a done task into a new open one that points back to it.

        ``note`` is the comment written on the new task; the app sends it in
        the user's language. The done task itself stays as it is.
        """
        today_s = self._today(today)
        with self._lock:
            d = self.load()
            old = d.tasks[self._find(d, task_id)]
            if old["status"] != "done":
                raise ValidationError(f"{task_id}: only done tasks reopen")
            parent = old.get("parent")
            if parent and d.tasks[self._find(d, parent)]["status"] == "done":
                parent = None
            text = (note or "").strip() or (
                f"Reopened from {old['id']} (closed {old['closed']})."
            )
            task = normalize(
                {
                    "id": self._next_id(d.tasks),
                    "prio": old["prio"],
                    "area": old.get("area"),
                    "status": "open",
                    "text": old["text"],
                    "parent": parent,
                    "log": [
                        {"date": today_s, "kind": "comment", "text": text}
                    ],
                    "created": today_s,
                }
            )
            d.tasks.append(task)
            self._save(d, [task])
        return task

    def compact_priorities(self) -> list[dict]:
        """Close the gaps between priorities, keeping their order.

        The priorities of open and in-progress tasks become 1, 2, 3, ...
        (0 stays "no priority"); done tasks keep theirs. Returns the tasks
        that changed.
        """
        with self._lock:
            d = self.load()
            used = sorted(
                {t["prio"] for t in d.tasks if t["status"] != "done"} - {0}
            )
            new_prio = {p: n for n, p in enumerate(used, 1)}
            changed = []
            for n, t in enumerate(d.tasks):
                if t["status"] == "done" or t["prio"] == 0:
                    continue
                if new_prio[t["prio"]] != t["prio"]:
                    d.tasks[n] = {**t, "prio": new_prio[t["prio"]]}
                    changed.append(d.tasks[n])
            if changed:
                self._save(d, changed)
        return changed

    # ---------- restore points ----------
    def create_restore_point(self, note: str = "") -> dict:
        """Save a full copy of the data and return its description."""
        with self._lock:
            return restore.create_point(self.backend, self.restore_dir, note)

    def restore_points(self) -> list[dict]:
        """List the restore points for this storage, newest first."""
        return restore.list_points(self.backend, self.restore_dir)

    def restore(self, name: str) -> dict:
        """Bring back the data of point ``name``.

        The current state is saved as a new point first, so a restore can
        itself be undone. Returns that safety point.
        """
        with self._lock:
            names = {p["name"] for p in self.restore_points()}
            if name not in names:
                raise KeyError(name)
            safety = restore.create_point(
                self.backend, self.restore_dir, f"before restoring {name}"
            )
            restore.restore_point(self.backend, self.restore_dir, name)
            self._recent.clear()  # undo no longer matches the data
        return safety

    def add_area(self, name: str) -> dict:
        """Create an area from its display name and return it."""
        name = name.strip() if isinstance(name, str) else ""
        if not name or len(name) > 60:
            raise ValidationError("area name must have 1 to 60 characters")
        with self._lock:
            d = self.load()
            for a in d.areas:
                if a["name"].casefold() == name.casefold():
                    return a  # already there: reuse it
            area = {"key": area_key(name, {a["key"] for a in d.areas}),
                    "name": name}  # fmt: skip
            d.areas.append(area)
            self.backend.save(d, set())
        return area


__all__ = ["MAX_PRIO", "Store", "ValidationError"]

"""The task model: fields, validation and the rules every backend shares."""

from __future__ import annotations

import datetime as dt
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

STATUSES = ("open", "in_progress", "done")  # to do, in progress, done
LOG_KINDS = ("comment", "solution")
MAX_PRIO = 999  # 0 = no priority, 1 = most urgent
MAX_TEXT = 2000
FIELD_ORDER = (
    "id",
    "prio",
    "area",
    "status",
    "text",
    "due",
    "parent",
    "log",
    "created",
    "closed",
)
REQUIRED = ("id", "prio", "status", "text")
EDITABLE = frozenset({"prio", "area", "status", "text", "due", "parent"})
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ValidationError(ValueError):
    """Raised when a task or a change does not pass validation."""


@dataclass
class Data:
    """Everything one backend holds."""

    tasks: list[dict] = field(default_factory=list)
    areas: list[dict] = field(default_factory=list)
    settings: dict = field(default_factory=dict)


def is_date(value: Any) -> bool:
    """Return True for a real calendar date written as YYYY-MM-DD."""
    if not isinstance(value, str) or not _DATE.match(value):
        return False
    try:
        dt.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def normalize(task: dict) -> dict:
    """Return the task with canonical key order and empty fields dropped."""
    out = {
        k: task[k] for k in FIELD_ORDER if task.get(k) not in (None, "", [])
    }
    for key in ("id", "parent"):
        if key in out:
            out[key] = str(out[key])
    return out


def log_errors(log: Any) -> list[str]:
    """List what is wrong with a task's comment and solution list."""
    if not isinstance(log, list):
        return ["log must be a list"]
    errors = []
    for n, entry in enumerate(log, 1):
        if not isinstance(entry, dict):
            errors.append(f"log entry {n} must be an object")
            continue
        if set(entry) != {"date", "kind", "text"}:
            errors.append(f"log entry {n} needs exactly date, kind, text")
        if not is_date(entry.get("date")):
            errors.append(f"log entry {n}: date must be YYYY-MM-DD")
        if entry.get("kind") not in LOG_KINDS:
            errors.append(f"log entry {n}: kind must be one of {LOG_KINDS}")
        text = entry.get("text")
        if not isinstance(text, str) or not text.strip():
            errors.append(f"log entry {n}: text must not be empty")
        elif len(text) > MAX_TEXT:
            errors.append(f"log entry {n}: text longer than {MAX_TEXT}")
    return errors


def task_errors(task: dict, area_keys: set[str]) -> list[str]:
    """List everything wrong with a single task (empty list = valid)."""
    errors = [
        f"missing field '{f}'" for f in REQUIRED if task.get(f) in (None, "")
    ]
    unknown = set(task) - set(FIELD_ORDER)
    if unknown:
        errors.append(f"unknown field(s): {', '.join(sorted(unknown))}")
    prio = task.get("prio")
    if "prio" in task and (
        isinstance(prio, bool)
        or not isinstance(prio, int)
        or not 0 <= prio <= MAX_PRIO
    ):
        errors.append(f"prio must be a whole number from 0 to {MAX_PRIO}")
    if "status" in task and task["status"] not in STATUSES:
        errors.append(f"status must be one of {STATUSES}")
    if "area" in task and task["area"] not in area_keys:
        errors.append(f"unknown area '{task['area']}'")
    if "text" in task and not isinstance(task["text"], str):
        errors.append("text must be a string")
    elif len(task.get("text", "")) > MAX_TEXT:
        errors.append(f"text longer than {MAX_TEXT} characters")
    for key in ("due", "created", "closed"):
        if key in task and not is_date(task[key]):
            errors.append(f"{key} must be a date YYYY-MM-DD")
    if "parent" in task and str(task["parent"]) == str(task.get("id")):
        errors.append("a task cannot be its own parent")
    if "log" in task:
        errors += log_errors(task["log"])
    if task.get("status") == "done" and "closed" not in task:
        errors.append("done task needs a 'closed' date")
    return errors


def parent_cycle(tasks: list[dict]) -> str | None:
    """Return the id of a task whose parent chain loops, if any."""
    parent = {str(t["id"]): t.get("parent") for t in tasks if "id" in t}
    for start in parent:
        seen, node = set(), start
        while node is not None:
            if node in seen:
                return start
            seen.add(node)
            node = parent.get(node)
    return None


def area_key(name: str, taken: set[str]) -> str:
    """Make a short, unique key such as ``money-taxes`` from an area name."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore")
    base = re.sub(r"[^a-z0-9]+", "-", plain.decode().lower()).strip("-")
    base = base[:30] or "area"
    key, n = base, 2
    while key in taken:
        key, n = f"{base}-{n}", n + 1
    return key

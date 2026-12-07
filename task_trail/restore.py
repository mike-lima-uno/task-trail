"""Restore points: full copies of the data that can be brought back later.

Each point is a folder in ``restore/`` next to the data, named after the
time it was made, for example ``data/restore/2026-12-07_17-45-03/``. It holds
a copy of the JSON folder or of the SQLite file, and a small
``point.json`` with the date, the storage and the number of tasks.
"""

from __future__ import annotations

import datetime as dt
import json
import shutil
import sqlite3
from pathlib import Path

from .backends import JsonBackend, SqliteBackend

NAME_FORMAT = "%Y-%m-%d_%H-%M-%S"


def _storage(backend: JsonBackend | SqliteBackend) -> str:
    return "sqlite" if isinstance(backend, SqliteBackend) else "json"


def _sqlite_copy(source: Path, target: Path) -> None:
    """Copy a database consistently, even while it is open."""
    src, dst = sqlite3.connect(source), sqlite3.connect(target)
    try:
        src.backup(dst)
    finally:
        src.close()
        dst.close()


def create_point(
    backend: JsonBackend | SqliteBackend,
    restore_dir: Path,
    note: str = "",
    now: dt.datetime | None = None,
) -> dict:
    """Copy the current data into a new restore point and describe it."""
    now = now or dt.datetime.now()
    name = now.strftime(NAME_FORMAT)
    folder = restore_dir / name
    n = 2
    while folder.exists():  # two points in the same second
        folder = restore_dir / f"{name}_{n}"
        n += 1
    folder.mkdir(parents=True)
    if isinstance(backend, SqliteBackend):
        _sqlite_copy(backend.path, folder / "tasktrail.db")
    else:
        shutil.copytree(backend.dir, folder / "json")
    info = {
        "name": folder.name,
        "created": now.isoformat(timespec="seconds"),
        "storage": _storage(backend),
        "tasks": len(backend.load().tasks),
        "note": note,
    }
    text = json.dumps(info, ensure_ascii=False, indent=2) + "\n"
    (folder / "point.json").write_text(text, encoding="utf-8")
    return info


def list_points(
    backend: JsonBackend | SqliteBackend, restore_dir: Path
) -> list[dict]:
    """Restore points for this kind of storage, newest first."""
    points = []
    if restore_dir.is_dir():
        for info_file in restore_dir.glob("*/point.json"):
            info = json.loads(info_file.read_text(encoding="utf-8"))
            if info.get("storage") == _storage(backend):
                points.append(info)
    return sorted(points, key=lambda p: p["name"], reverse=True)


def restore_point(
    backend: JsonBackend | SqliteBackend, restore_dir: Path, name: str
) -> None:
    """Replace the current data with the copy kept in point ``name``."""
    folder = restore_dir / name
    if (
        "/" in name
        or "\\" in name
        or name.startswith(".")
        or not (folder / "point.json").exists()
    ):
        raise KeyError(name)
    if isinstance(backend, SqliteBackend):
        _sqlite_copy(folder / "tasktrail.db", backend.path)
        return
    staging = backend.dir.with_name(backend.dir.name + ".restoring")
    if staging.exists():
        shutil.rmtree(staging)
    shutil.copytree(folder / "json", staging)
    old = backend.dir.with_name(backend.dir.name + ".replaced")
    if old.exists():
        shutil.rmtree(old)
    backend.dir.rename(old)
    staging.rename(backend.dir)
    shutil.rmtree(old)

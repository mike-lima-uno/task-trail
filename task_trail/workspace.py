"""Folders Task Trail needs, created on the first start.

Layout::

    data/json/              your tasks, JSON Lines (default)
    data/json/done/         done tasks, one file per year
    data/sqlite/            your tasks, SQLite        (--sqlite)
    sample/data/            demo data, kept in Git
    sample/json/            working copy of the demo  (--test)
    sample/sqlite/          demo as SQLite            (--test --sqlite)
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from .backends import JsonBackend, SqliteBackend
from .model import Data
from .store import Store

ROOT = Path(__file__).resolve().parent.parent
OLD_LAYOUT_FILES = ("tasks.jsonl", "areas.json", "settings.json", "done")
DEFAULT_SETTINGS = {"title": "Task Trail", "lang": "en"}


def ensure_data_folder(root: Path = ROOT) -> list[str]:
    """Create the parts of ``data/`` that are missing; list what was made."""
    data = root / "data"
    created = []
    for folder in (data / "json" / "done", data / "sqlite"):
        if not folder.is_dir():
            folder.mkdir(parents=True)
            created.append(folder.relative_to(root).as_posix() + "/")
    defaults = {
        data / "json" / "settings.json": DEFAULT_SETTINGS,
        data / "json" / "areas.json": {"areas": []},
    }
    for path, content in defaults.items():
        if not path.exists():
            text = json.dumps(content, ensure_ascii=False, indent=2) + "\n"
            path.write_text(text, encoding="utf-8", newline="\n")
            created.append(path.relative_to(root).as_posix())
    tasks = data / "json" / "tasks.jsonl"
    if not tasks.exists():
        tasks.write_text("", encoding="utf-8")
        created.append(tasks.relative_to(root).as_posix())
    return created


def old_layout(root: Path = ROOT) -> list[str]:
    """Files of the first version that still sit directly in ``data/``."""
    data = root / "data"
    return [
        name
        for name in OLD_LAYOUT_FILES
        if (data / name).exists() and not (data / "json" / name).exists()
    ]


def open_store(
    test: bool, sqlite: bool, reset: bool = False, root: Path = ROOT
) -> Store:
    """Pick the folder and backend for the flags; prepare them if needed."""
    sample = root / "sample" / "data"
    if not test:
        ensure_data_folder(root)
    base = root / ("sample" if test else "data")
    if sqlite:
        db = base / "sqlite" / "tasktrail.db"
        if reset and db.exists():
            db.unlink()
        backend = SqliteBackend(db)
        if backend.created and test:  # the demo database starts filled
            demo = JsonBackend(sample).load()
            backend.save(demo, {t["id"] for t in demo.tasks})
        elif backend.created:  # a new database starts with your settings
            mine = JsonBackend(base / "json").load()
            backend.save(Data(settings=mine.settings), set())
        return Store(backend)
    folder = base / "json"
    if test and (reset or not folder.exists()):
        if folder.exists():
            shutil.rmtree(folder)
        shutil.copytree(sample, folder)
    return Store(JsonBackend(folder))

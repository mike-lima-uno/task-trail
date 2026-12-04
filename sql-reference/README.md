# SQL reference (optional SQLite)

Task Trail runs on a JSON Lines file (`data/tasks.jsonl`) and **does not need a
database**. This folder is for people who would rather work with SQL. It
describes the same data as an SQLite database, one query per file.

## Contents

| Folder | What is in it |
|---|---|
| `schema/` | Creates the tables, indexes and a view. Run the files in order (`01_` … `08_`) |
| `populate/` | Fills the tables with the demo data from `sample-data/` |
| `queries/` | Everyday queries: open tasks, deadlines, overdue, counts, add, mark done, reopen |
| `build_db.py` | Runs `schema/` and `populate/` for you (Python standard library only) |

## Option 1: with Python (no download)

```bash
python sql-reference/build_db.py                          # demo data → tasktrail.db
python sql-reference/build_db.py --data data --db my.db   # your own data folder
```

`--force` replaces an existing database file. `*.db` files are in
`.gitignore`, so they are never committed.

## Option 2: with the SQLite command-line tool

1. Download the *sqlite-tools* bundle for your system from
   <https://sqlite.org/download.html> and unzip `sqlite3` somewhere on your
   `PATH`.
2. Run the files in order (`.read` runs one SQL file):

```text
sqlite3 tasktrail.db
sqlite> PRAGMA foreign_keys = ON;
sqlite> .read sql-reference/schema/01_create_table_areas.sql
sqlite> .read sql-reference/schema/02_create_table_tasks.sql
...       (all files in schema/, then all files in populate/)
sqlite> .mode box
sqlite> .read sql-reference/queries/deadlines.sql
```

Graphical tools such as [DB Browser for SQLite](https://sqlitebrowser.org/)
open the same `.db` file.

## How the JSON fields map to columns

The columns have the same names as the JSON fields, in `snake_case`:
`dueNote` → `due_note`, `linkText` → `link_text`. `position` keeps the line
order of `tasks.jsonl`. The `CHECK` constraints in `02_create_table_tasks.sql`
repeat the validation rules of `task_trail/store.py`, so invalid rows are
rejected in both places.

## Good to know

- `PRAGMA foreign_keys = ON` must be run once per connection. Without it,
  SQLite does not check the `area` references.
- The database is a copy. The app keeps writing to `tasks.jsonl`. Rebuild
  the database with `--force` to see the latest changes.
- After changing `sample-data/`, run `python sql-reference/build_db.py
  --write-populate` to refresh `populate/`. A test fails if you forget.

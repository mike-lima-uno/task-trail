# SQLite reference

Task Trail keeps its data in JSON Lines files by default. Started with
`--sqlite`, it keeps the same data in an SQLite database instead, and this
folder is where that database comes from.

| Folder | What is in it |
|---|---|
| `schema/` | Creates the tables, indexes and a view. The app runs these files, in order, every time it opens a database |
| `queries/` | Everyday queries, one per file: open tasks, deadlines, overdue, in progress, counts, subtasks, solutions, add, mark done |

## Where the databases are

| Command | Database |
|---|---|
| `start.bat --sqlite` | `data/sqlite/tasktrail.db`: your tasks, starts empty (with your settings) |
| `start.bat --test --sqlite` | `sample/sqlite/tasktrail.db`: the demo data |
| `start.bat --test --sqlite --reset` | the demo database, rebuilt |

`*.db` files are in `.gitignore`, so they are never committed.

## Looking inside with the SQLite tool

1. Download the *sqlite-tools* bundle for your system from
   <https://sqlite.org/download.html> and unzip `sqlite3` somewhere on your
   `PATH`.
2. Open a database and run a query file (`.read` runs one SQL file):

```text
sqlite3 sample/sqlite/tasktrail.db
sqlite> PRAGMA foreign_keys = ON;
sqlite> .mode box
sqlite> .read reference/sqlite/queries/deadlines.sql
```

Graphical tools such as [DB Browser for SQLite](https://sqlitebrowser.org/)
open the same file. Close them before you start Task Trail: SQLite allows one
writer at a time.

## How the JSON fields map to the tables

| JSON | SQLite |
|---|---|
| one line of `tasks.jsonl` or `done/<year>.jsonl` | one row of `tasks` (`position` keeps the order) |
| the `log` list of a task | rows of `task_log` (`task_id`, `position`) |
| `areas.json` | `areas` |
| `settings.json` | `settings` (`key`, `value`) |

The `CHECK` constraints in `02_create_table_tasks.sql` repeat the rules of
`task_trail/model.py`, so invalid rows are rejected in both places.

## Good to know

- `PRAGMA foreign_keys = ON` must be run once per connection. Without it,
  SQLite does not check the `area` and `parent` references.
- A done task is final in the app. If you change one by hand, the app shows
  the change but never changes it back.

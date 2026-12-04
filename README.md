# Task Trail

A local, Git-friendly task backlog. Your tasks live in a plain JSON Lines file
on your own computer. A small Python server shows them in the browser, and every
click is written back to that file at once. Commit the file and Git becomes the
history of what you planned and what you got done.

![Task Trail with demo data](docs/screenshot.png)

## Why

- **No cloud, no account.** The server binds to `127.0.0.1` only, so your data never leaves your machine.
- **No dependencies.** Python 3.10+ standard library and one HTML page. Nothing to `pip install`.
- **Diffs you can read.** One task per line, keys in a fixed order. Ticking a task off is a one-line change in `git diff`.
- **Editable by hand.** It is just text. Fix a typo in your editor and the page picks it up when the window gets focus again.

## Features

- Priority tabs (P1–P4 and "no priority") with live counts
- A deadline rail: dated tasks sorted by date, overdue in red. Click one to jump to the task
- Filters by area, full-text search, and "only waiting for a reply"
- Tick a task to mark it done (records the `closed` date). Untick to reopen
- Shift+click a task's text to switch it between *open* and *waiting*
- A "probably done" review section with *confirm* / *reopen* buttons
- Add tasks from the page. Labels autocomplete and pick their usual area
- Links on tasks, references between tasks (`ref`), and a "someday / maybe" list
- UI in English or Brazilian Portuguese (`settings.json`)
- Light and dark mode follow the system

## Quick start

```bash
git clone https://github.com/mike-lima-uno/task-trail.git
cd task-trail
python -m task_trail          # Windows: double-click start.bat
```

The browser opens at <http://127.0.0.1:8765/>. On the first run, `data/` is
created from `sample-data/`, so you start with the demo backlog. Replace it with
your own tasks.

```bash
python -m task_trail validate             # check data/ for errors
python -m task_trail --data D:/my-tasks   # use another data folder
python -m task_trail --port 8766 --no-browser
```

## JSON by default, SQLite if you want

Task Trail is built to run on a **JSON Lines file**. There is no database to
install, and every change is a readable line in `git diff`. If you would rather
work with SQL, [`sql-reference/`](sql-reference/README.md) has the same data
model for **SQLite**, one query per file: the schema, the demo data and
everyday queries. You can build a database with
`python sql-reference/build_db.py` or with the `sqlite3` tool, which you
download and run on your own computer. This is optional, and the app itself
does not use it.

## Keeping your own data private

`data/` is listed in `.gitignore`, so your personal tasks never end up in this
repository. To version them anyway, make `data/` a separate **private** repo:

```bash
cd data
git init
git add . && git commit -m "My backlog"
git branch -M main
git remote add origin https://github.com/<you>/task-trail-data.git   # private!
git push -u origin main
```

Code and data now have separate histories. The code repo can be public, and
the data repo stays private.

## Data format

`data/tasks.jsonl`: one task per line.

```json
{"id": "1003", "prio": 1, "label": "JOBS", "area": "work", "status": "open", "text": "Update the CV and send it to the recruiter.", "due": "2026-12-07", "link": "https://example.com/job", "linkText": "Job posting", "created": "2026-12-01"}
```

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Unique string. New tasks get the next number |
| `prio` | yes | `1` (urgent) … `4`, or `0` for none |
| `label` | yes | Short tag, e.g. `TAXES` |
| `area` | yes | A key from `areas.json` |
| `status` | yes | `open`, `waiting`, `review` (probably done) or `done` |
| `text` | yes | What to do |
| `due`, `dueNote` | no | Date `YYYY-MM-DD` and an optional human label for it |
| `ref` | no | Id of a related task |
| `link`, `linkText` | no | An `http(s)` link shown on the task |
| `note` | no | Extra context, e.g. why it is done |
| `created`, `closed` | no | Set automatically by the app |

The other files in the data folder:

- `areas.json`: the areas you group tasks by
- `settings.json`: page title and language (`en` or `pt-BR`)
- `someday.json`: loose ideas grouped by topic

## Project layout

```
task_trail/   store.py (read, validate, atomic write) · server.py (HTTP + JSON API) · __main__.py (CLI)
app/          index.html · app.js · style.css · i18n.js
sample-data/  demo backlog used for the first run and in CI
sql-reference/ optional SQLite version: schema, demo data, queries (one per file)
tests/        unittest suite for the store and the API
```

### API

| Method | Path | Body |
|---|---|---|
| `GET` | `/api/data` | Returns settings, areas, tasks and the someday list |
| `POST` | `/api/tasks` | New task fields, returns the created task |
| `PATCH` | `/api/tasks/<id>` | Fields to change, e.g. `{"status": "done"}` |

The server only answers requests addressed to `127.0.0.1` / `localhost`, which
blocks DNS rebinding. It only accepts JSON bodies, which blocks cross-site form
posts. Writes go to a temporary file first and then replace `tasks.jsonl`
atomically.

## Development

```bash
python -m unittest -v
ruff check .          # style check, configured in pyproject.toml
```

All code, comments and documentation are in English. Python follows
[PEP 8](https://peps.python.org/pep-0008/) (code style, 79-character lines)
and [PEP 257](https://peps.python.org/pep-0257/) (docstrings). CI runs the
style check and the tests on Linux and Windows with Python 3.10 and 3.13.

Branches and commits: [WORKFLOW.md](WORKFLOW.md) (`dev` → `main`, fast-forward only).
Short guides: [GitHub CLI](docs/gh-cli.md) · [Ruff](docs/ruff.md).

## License

MIT

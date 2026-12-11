# Changelog

All notable changes to Task Trail. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/).

## [0.1.0] – 2026-12-11

First public version: a local task backlog that runs on your own computer.

### Features

- Tasks in plain JSON Lines files (`data/json/`), one task per line, so every
  change is a readable `git diff`; or in SQLite with `--sqlite`
- Three statuses: to do, in progress, done. Done tasks move to
  `done/<year>.jsonl` and are final; "Reopen as new" copies them
- One minute to undo a task closed by mistake
- Subtasks, comments and solutions; adding a solution can close the task
- Priorities P1, P2, P3, P4+ and none, with "Reorder priorities"
- Deadline rail with overdue tasks in red, and a warning when a subtask is due
  after its main task
- Areas (optional, created on the spot), search, select mode for bulk changes
- Restore points from the ☰ menu (`data/restore/`)
- Test mode with demo data (`--test`), on its own port
- Nine languages: English, German, French, Spanish, Italian, Russian,
  Ukrainian, and Portuguese from Brazil and from Portugal
- No dependencies: Python 3.10+ standard library only; the server listens on
  `127.0.0.1` only

[0.1.0]: https://github.com/mike-lima-uno/task-trail/releases/tag/v0.1.0

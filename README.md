# Task Trail

Table of Contents

<!-- vscode-markdown-toc -->
* [Introduction](#Introduction)
	* [Who is it for](#Whoisitfor)
* [Why](#Why)
* [Features](#Features)
* [Getting Started](#GettingStarted)
	* [Requirements](#Requirements)
	* [Installation](#Installation)
	* [Usage](#Usage)
* [JSON by default, SQLite if you want](#JSONbydefaultSQLiteifyouwant)
* [Keeping your own data private](#Keepingyourowndataprivate)
* [Data format](#Dataformat)
* [Project Structure](#ProjectStructure)
	* [API](#API)
* [Short guide about the git flow](#Shortguideaboutthegitflow)
* [Help with translations](#Helpwithtranslations)
* [Contributing](#Contributing)
* [Development](#Development)
* [License](#License)
* [Development Notes](#DevelopmentNotes)
* [About the Author](#AbouttheAuthor)

<!-- vscode-markdown-toc-config
	numbering=false
	autoSave=true
	/vscode-markdown-toc-config -->
<!-- /vscode-markdown-toc -->

## <a name='Introduction'></a>Introduction

Task Trail is a local, Git-friendly task backlog. Your tasks live in plain
JSON Lines files on your own computer, or in an SQLite database if you prefer.
A small Python server shows them in your browser, and every click is saved at
once.

![Task Trail with demo data](docs/screenshot.png)

### <a name='Whoisitfor'></a>Who is it for

Task Trail is made for two kinds of people:

- **People who simply want to use it.** You do not need to be a programmer.
  The app runs only on your own computer: there is no account, no cloud and no
  tracking, and it never asks anything about you or your data. Your tasks stay
  in a folder you can see, copy and back up.
- **Developers who want to contribute.** The code is small, tested and has no
  dependencies. See [Contributing](#Contributing).

Running only on your machine has a price, and it is on purpose: Task Trail
does not sync with your phone, does not send reminders and does not connect to
web services such as Google Calendar. If you need that, a cloud app is the
better choice. If you want your tasks to stay with you, read on.

## <a name='Why'></a>Why

- **No cloud, no account.** The server binds to `127.0.0.1` only, so your data never leaves your machine.
- **No dependencies.** Python 3.10+ standard library and one HTML page. Nothing to `pip install`.
- **Diffs you can read.** One task per line, keys in a fixed order. A change is a one-line change in `git diff`.
- **Simple on purpose.** Three states, like on paper: to do, in progress, done.

## <a name='Features'></a>Features

- Priorities are plain numbers (1 = most urgent, 0 = none), shown as P1, P2, P3, P4+ and none. "Reorder priorities" closes the gaps after asking
- A deadline rail: dated tasks sorted by date, overdue in red. Click one to jump to the task
- Subtasks are shown under their main task, with a "2/3 subtasks" counter
- Comments and solutions on every task. Adding a solution asks whether to close the task
- Done is final: a done task moves to `done/<year>.jsonl` and is never changed again. For one minute after closing, "Undo" takes it back; after that, "Reopen as new" copies it into a new task
- In select mode the checkboxes select tasks; they never close one
- Restore points from the ☰ menu: save a full copy of the data in `data/restore/` and bring it back later. Restoring first saves the current state, so it can be undone too
- Links written in a task or a comment are listed under it
- Select several tasks to change priority, status or area, or to group them under a main task
- Areas are optional and can be created on the spot
- Search, area filters, light and dark mode
- Nine languages: English, German, French, Spanish, Italian, Russian, Ukrainian, and Portuguese from Brazil and from Portugal

## <a name='GettingStarted'></a>Getting Started

### <a name='Requirements'></a>Requirements

- [Python](https://www.python.org/downloads/) 3.10 or newer. On Windows, tick
  "Add python.exe to PATH" during the installation.
- A modern web browser.
- [Git](https://git-scm.com/) is optional: you can also download the project
  as a ZIP file from GitHub (**Code → Download ZIP**).

### <a name='Installation'></a>Installation

```bash
git clone https://github.com/mike-lima-uno/task-trail.git
cd task-trail
```

### <a name='Usage'></a>Usage

On Windows, double-click `start.bat`. On any system, run
`python -m task_trail`. The browser opens the app; close the console window
to stop it.

Try it first with the demo data: `start.bat --test` opens it at
<http://127.0.0.1:8766/>. Your own tasks run without `--test`, on port 8765.

| Command (Windows: `start.bat …`) | Data |
|---|---|
| `python -m task_trail` | your tasks, JSON files in `data/json/` |
| `python -m task_trail --sqlite` | your tasks, SQLite in `data/sqlite/tasktrail.db` |
| `python -m task_trail --test` | demo, a working copy in `sample/json/` |
| `python -m task_trail --test --sqlite` | demo as SQLite in `sample/sqlite/` |
| `python -m task_trail --test --reset` | demo back to the original |
| `python -m task_trail validate` | check the data (add `--test` / `--sqlite`) |

The demo and your own data can run at the same time, on different ports.

You do not need to create any folder: on the first start Task Trail creates
`data/json/` (with `done/`, `settings.json` and `areas.json`) and
`data/sqlite/`, and prints what it made. A new SQLite database for your own
tasks starts empty, with your settings; the demo database starts with the
demo data. `sample/json/` and `sample/sqlite/` are working copies made from
`sample/data/`, so testing never changes the files kept in Git.

## <a name='JSONbydefaultSQLiteifyouwant'></a>JSON by default, SQLite if you want

JSON Lines is the default: nothing to install, and `git diff` shows every
change. With `--sqlite` the same app keeps the same data in an SQLite file
instead. The schema is in [`reference/sqlite/`](reference/sqlite/README.md),
together with everyday queries, one per file.

## <a name='Keepingyourowndataprivate'></a>Keeping your own data private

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

## <a name='Dataformat'></a>Data format

`data/json/tasks.jsonl` holds the tasks to do and in progress, one per line.
`data/json/done/2026.jsonl` holds the tasks closed in 2026.

```json
{"id": "1004", "prio": 2, "area": "work", "status": "open", "text": "Prepare a project walkthrough.", "parent": "1003", "log": [{"date": "2026-12-07", "kind": "comment", "text": "Ten minutes max."}], "created": "2026-12-01"}
```

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Unique number as text. New tasks get the next number |
| `prio` | yes | `1` (most urgent) and up, `0` for none |
| `status` | yes | `open` (to do), `in_progress` (someone is on it, or waiting for an answer) or `done` |
| `text` | yes | What to do. Links in it are listed under the task |
| `area` | no | A key from `areas.json` |
| `due` | no | Date `YYYY-MM-DD` |
| `parent` | no | Id of the main task, for a subtask |
| `log` | no | Comments and solutions: `date`, `kind` (`comment` or `solution`), `text` |
| `created`, `closed` | no | Set by the app |

The same folder has `areas.json` (the areas) and `settings.json` (page title
and language: `en`, `de`, `fr`, `es`, `it`, `ru`, `uk`, `pt-BR` or `pt-PT`). A string missing
in a language falls back to English.

## <a name='ProjectStructure'></a>Project Structure

```
task_trail/      model.py (rules) · store.py (operations) · backends.py (JSON, SQLite)
                 restore.py (restore points) · workspace.py (folders)
                 server.py (HTTP + JSON API) · __main__.py
app/             index.html · app.js · style.css · i18n.js
sample/data/     demo data, kept in Git
reference/sqlite schema (used by --sqlite) and example queries
tests/           unittest suite, run against both backends
```

### <a name='API'></a>API

| Method | Path | Body |
|---|---|---|
| `GET` | `/api/data` | Returns settings, areas, tasks and the mode |
| `POST` | `/api/tasks` | New task fields, returns the created task |
| `PATCH` | `/api/tasks/<id>` | Fields to change, e.g. `{"prio": 2}` |
| `PATCH` | `/api/tasks` | `{"ids": [...], "fields": {...}}`: the same change for several tasks |
| `POST` | `/api/tasks/<id>/log` | `{"kind": "comment" \| "solution", "text": "...", "close": true}` |
| `POST` | `/api/tasks/<id>/undo` | Take back a task closed less than a minute ago |
| `POST` | `/api/tasks/<id>/reopen` | Copy a done task into a new open one |
| `POST` | `/api/areas` | `{"name": "Garden"}`, returns the new area |
| `POST` | `/api/priorities/compact` | Close the gaps between priorities, returns the changed tasks |
| `GET` / `POST` | `/api/restore-points` | List the restore points / create one |
| `POST` | `/api/restore-points/<name>/restore` | Bring back a restore point (the current state is saved first) |

The server only answers requests addressed to `127.0.0.1` / `localhost`, which
blocks DNS rebinding. It only accepts JSON bodies, which blocks cross-site form
posts. JSON files are written to a temporary file first and then replaced
atomically. Every change is validated before it is saved.

## <a name='Shortguideaboutthegitflow'></a>Short guide about the git flow

This project uses two branches: development commits go to `dev`, and `main` is
fast-forwarded when the work is ready. The full guide, with a diagram, is in
[WORKFLOW.md](WORKFLOW.md).

```bash
git switch dev
ruff check . && python -m unittest
git add -A && git diff --cached --check
git commit -m "Describe the change"

git switch main
git merge --ff-only dev
git switch dev
```

## <a name='Helpwithtranslations'></a>Help with translations

Task Trail speaks English, German, French, Spanish, Italian, Russian,
Ukrainian, and Portuguese from Brazil and from Portugal. Apart from English
and Brazilian Portuguese, the translations have not been checked by native
speakers yet, so some words may sound odd. Corrections are very welcome.

All interface text is in one file, [`app/i18n.js`](app/i18n.js): one block per
language, with the same keys as the English block. There are two ways to send
a correction:

- **Edit the file and open a pull request.** Change only the text between the
  quotes, keep the keys and the `${...}` placeholders as they are, and open the
  pull request against the `dev` branch (see [CONTRIBUTING.md](CONTRIBUTING.md)). You
  can also edit the file directly on GitHub with the pencil button: GitHub
  creates the branch and the pull request for you.
- **Open an issue** if you prefer not to touch the code. Name the language,
  write the current text and the text you suggest, for example
  *"de: 'Fällig am' → 'Fälligkeitsdatum'"*. Someone will make the change.

A new language is welcome too: copy the English block, translate it, and add
the language code to `settings.json`. A text left out falls back to English.

## <a name='Contributing'></a>Contributing

Bug reports, ideas, translations and code are welcome. Please read
[CONTRIBUTING.md](CONTRIBUTING.md) first. What is planned next is in
[ROADMAP.md](ROADMAP.md), and what changed in each version is in
[CHANGELOG.md](CHANGELOG.md).

## <a name='Development'></a>Development

```bash
python -m unittest -v
ruff check .          # style check, configured in pyproject.toml
```

All code, comments and documentation are in English. Python follows
[PEP 8](https://peps.python.org/pep-0008/) (code style, 79-character lines)
and [PEP 257](https://peps.python.org/pep-0257/) (docstrings). CI runs the
style check and the tests on Linux and Windows with Python 3.10 and 3.13.

Short guides: [GitHub CLI](docs/gh-cli.md) · [Ruff](docs/ruff.md).

## <a name='License'></a>License

Copyright (c) 2026 Cicero Lima

This project is licensed under the MIT License: see the [LICENSE](LICENSE)
file for the full text. In short, you may use, copy, change and share the code,
also in commercial projects, as long as the copyright notice and the license
text stay with it. The software comes without any warranty.

## <a name='DevelopmentNotes'></a>Development Notes

Parts of the implementation and documentation were developed with assistance
from an AI coding assistant. The author reviewed and remains responsible for
the final code.

## <a name='AbouttheAuthor'></a>About the Author

I'm [mike-lima-uno](https://github.com/mike-lima-uno).

Cicero Lima holds an M.Sc. in Mechanical Engineering and is a PCAP-certified
Python developer. He is currently attending a German FIAE training program
with the goal of becoming an IHK-certified IT professional.

After many years of developing with Python, Siemens PLCs and WinCC, and later
with JavaScript, Google Workspace and Google Apps Script, he enjoys building
practical applications and understanding how software works from the ground
up. His interests include Python development, algorithms, Linux and
open source, IT security and software architecture.

Task Trail started as a way to replace a pile of paper to-do lists with
something simple, private and version-controlled, and grew into a small,
well-tested project to share with fellow students.

Feedback, code reviews and suggestions are always welcome:
[LinkedIn](https://de.linkedin.com/in/cicero-mlima) ·
[GitHub](https://github.com/mike-lima-uno)

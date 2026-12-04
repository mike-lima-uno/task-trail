# Ruff: a short guide

[Ruff](https://docs.astral.sh/ruff/) is a Python **linter** and **formatter**.
It reads your `.py` files without running them and reports what breaks the
style rules or looks like a bug: lines that are too long, unused imports,
undefined names, public functions without a docstring.

## Why Ruff

- **One tool instead of many.** It replaces flake8 (PEP 8), pydocstyle
  (PEP 257), isort (import order), pyupgrade and black (formatting).
- **Fast.** It is written in Rust and checks a whole project in milliseconds,
  so you can run it on every save.
- **Rules live in the repo.** The configuration in `pyproject.toml` is the same
  for the editor, the terminal and CI, so everyone checks the same rules.
- **Fixes, not just complaints.** Many issues are fixed automatically.
- **Widely used.** It is the common choice in modern Python projects.

## Setup (once)

```powershell
pip install ruff
```

In VS Code, install the **Ruff** extension. It reads `pyproject.toml` and
underlines problems while you type.

## Commands

| Command | What it does |
|---|---|
| `ruff check .` | Check all files and list the problems |
| `ruff check . --fix` | Also fix what can be fixed safely |
| `ruff format .` | Format the code (line breaks, spaces, quotes) |
| `ruff format . --check` | Only report files that would be reformatted |
| `ruff rule E501` | Explain one rule |

Example output:

```
task_trail/store.py:58:80: E501 Line too long (87 > 79)
task_trail/store.py:116:9: D102 Missing docstring in public method
```

The output gives file, line and column, then the rule code, then the message.

## Rules used in this project

Set in `pyproject.toml` with `select = [...]`:

| Code | Source | Checks |
|---|---|---|
| `E`, `W` | pycodestyle | PEP 8: spacing, indentation, 79-character lines |
| `D` | pydocstyle | PEP 257: docstrings for modules, classes, functions |
| `F` | pyflakes | Real errors: unused imports, undefined names |
| `N` | pep8-naming | `snake_case` functions, `CapWords` classes |
| `I` | isort | Import order |
| `B` | bugbear | Patterns that often turn into bugs |
| `UP` | pyupgrade | Modern syntax for Python 3.10+ |

## Good to know

- **Run it before you commit.** CI runs `ruff check .` on every push. If it
  finds a problem, the run fails and GitHub shows a red ✗ on the commit.
- **Silence a single line** only when you have a reason, and say it:
  `x = 1  # noqa: E741 - name taken from the spec`
- **Ruff does not check types.** For that, use Pylance in VS Code (or mypy).
- **Help is built in.** `ruff --help` and `ruff rule --all` list everything.

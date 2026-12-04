@REM Hide the folder path in the prompt; commands are still shown.
@if defined PROMPT (set "OLD_PROMPT=%PROMPT%") else (set "OLD_PROMPT=$P$G")
@prompt $G$S

REM Run once. Works from any folder: goes to the repository root (one level above docs\).
cd /d "%~dp0.."

REM 1. Check: if empty, define it
git config --global user.name
git config --global user.email

REM 2. Create the repository and the branch dev
git init -b main
git commit --allow-empty -m "Initial commit"
git switch -c dev

REM 3. Checks (Python and ruff required)
pip install ruff
ruff check .
python -m unittest

REM 4. Commit on dev
git status --short
git add -A
git diff --cached --check
git commit -m "Add Task Trail: local, Git-friendly task backlog"

REM 5. Check if done
git log --oneline --graph --decorate --all

REM Restore the original prompt.
@prompt %OLD_PROMPT%
@set "OLD_PROMPT="
@pause

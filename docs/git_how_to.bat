# cd C:\<edit_your_path_here>\task-trail

# 1. check: if empty, define it
git config --global user.name
git config --global user.email

# 2. create the repository and the branch dev
git init -b main
git commit --allow-empty -m "Initial commit"
git switch -c dev

# 3. checks (python required, ruff required)
pip install ruff
ruff check .
python -m unittest

# 4. Commit on dev
git status --short
git add -A
git diff --cached --check
git commit -m "Add Task Trail: local, Git-friendly task backlog"

# 5. check if done
git log --oneline --graph --decorate --all
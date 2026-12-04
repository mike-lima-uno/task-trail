# Git workflow

This project uses two branches:

- `main` contains the published, stable version of the project.
- `dev` is where changes are developed, reviewed and committed.

Use fast-forward-only updates to keep the history linear. Do not force-push. If
a fast-forward is rejected or the branches have diverged, stop and inspect the
history before proceeding.

The repository is **local only** for now. The steps for connecting it to GitHub
are at the end.

![Git workflow: working folder, staging area, dev, main and later GitHub](docs/workflow.png)

## Create the repository and the development branch

Run this once. Check that Git knows who you are (set it only if it is empty):

```bash
git config --global user.name
git config --global user.email
# git config --global user.name "Your Name"
# git config --global user.email "you@example.com"
```

Then create the repository with an empty first commit on `main`, and branch
`dev` from it:

```bash
git init -b main
git commit --allow-empty -m "Initial commit"
git switch -c dev
```

## Develop on `dev`

After making changes, run the checks and inspect what will be committed:

```bash
git switch dev
ruff check .
python -m unittest
git status --short
git add -A
git diff --cached --check
git diff --cached
git commit -m "Describe the change"
```

Review the staged diff before committing, especially when using `git add -A`.
`data/` (your personal tasks) must never appear in `git status`. If it does,
stop and check `.gitignore`.

## Publish `dev` to `main`

When the changes are ready to publish:

```bash
git switch main
git merge --ff-only dev
git switch dev
```

If `git merge --ff-only dev` fails, do not force the merge. Inspect the
branches and commit graph first:

```bash
git log --oneline --graph --decorate --all
git status --short --branch
```

## Connect to GitHub (later)

Run this once, when the repository should go online
(see [docs/gh-cli.md](docs/gh-cli.md)):

```bash
gh repo create task-trail --public --source . --remote origin
git push -u origin main
git push -u origin dev
```

From then on, use the same steps as above with the remote:

```bash
# Develop on dev
git switch dev
git pull --ff-only origin dev
# ... checks, add, diff, commit as above ...
git push origin dev

# Publish dev to main
git switch main
git pull --ff-only origin main
git merge --ff-only dev
git push origin main
git switch dev
git pull --ff-only origin dev
```

## Useful checks

```bash
git branch
git status --short --branch
git log --oneline --graph --decorate --all
```

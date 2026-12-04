# GitHub CLI (`gh`): a short guide

`gh` is GitHub's official command-line tool. `git` moves commits between your
computer and a remote. `gh` handles the GitHub side: repositories, issues, pull
requests, Actions runs. You can do all of it without opening the website.

## Setup (once)

```powershell
winget install GitHub.cli     # install (Windows), then open a new terminal
gh auth login                 # GitHub.com → HTTPS → log in with a web browser
gh auth status                # which account am I using?
```

`gh auth login` also sets up `git` to use those credentials. `git push`
then works without asking for a password.

## Repositories

| Command | What it does |
|---|---|
| `gh repo create NAME --public --source . --push` | Create `NAME` on GitHub from the current folder and push it |
| `gh repo create NAME --private --source . --push` | Same, but only you can see it |
| `gh repo clone OWNER/NAME` | Download a repository |
| `gh repo view --web` | Open the current repository in the browser |
| `gh repo list` | List your repositories |
| `gh repo edit --description "…" --add-topic python` | Set the description and topics (good for a portfolio) |

`--source .` links the local repo (after `git init` and a first commit) to
the new GitHub repo. `--push` uploads the commits.

## Daily work

`gh` does not replace `git`. Commit and push with `git` as usual:

```powershell
git status
git add data/tasks.jsonl
git commit -m "Close 1111, add N12"
git push
```

## Issues, pull requests, Actions

| Command | What it does |
|---|---|
| `gh issue create` / `gh issue list` | Open or list issues (an issue is a to-do or bug report on GitHub) |
| `gh pr create` / `gh pr list` / `gh pr merge` | Pull requests: propose, review and merge a branch |
| `gh run list` / `gh run watch` | Check the CI runs (GitHub Actions) |
| `gh browse` | Open the current repository page in the browser |

## Good to know

- **Check the account first.** `gh auth status` shows who you are. Repositories are created under that account.
- **Public means public.** Anything you push to a public repo can be copied right away. Deleting it later does not undo that. Personal data belongs in a `--private` repo. Task Trail's `data/` folder is in `.gitignore` for this reason.
- **Help is built in.** `gh help` and `gh repo create --help` list every option.
- Manual: <https://cli.github.com/manual/>

# Roadmap

What comes next for Task Trail. Tick a box in the same pull request that
finishes the item.

## Next: 8 December 2026

- [ ] Test everything locally: `start.bat`, `--test`, `--sqlite`, the
      ☰ menu (restore points), undo, select mode, subtasks, reorder priorities
- [ ] Review the whole code base together, file by file
- [ ] Merge `dev` into `main` (fast-forward, see [WORKFLOW.md](WORKFLOW.md))
- [ ] Create the GitHub repository (public) and push `main` and `dev`
- [ ] Check that CI passes on GitHub (ruff and tests, Linux and Windows)
- [ ] Add Task Trail to the profile README (`mike-lima-uno/mike-lima-uno`)
- [ ] Share the project with the IBB FIAE course

## Open decisions

- [ ] Subtasks: keep several levels, or allow only one (a subtask of a
      subtask becomes its sibling)?
- [ ] Error and operations log in `data/logs/` (rotating, small): start, stop,
      storage used, refused changes, unexpected errors
- [ ] Keep `data/` in its own private repository (`task-trail-data`)?

## Ideas

- [ ] Native speakers review the translations: de, fr, es, it, ru, uk, pt-PT
- [ ] Choose the language from the ☰ menu instead of `settings.json`
- [ ] Keyboard shortcuts: `1`–`4` and `0` for the priority of the open task
- [ ] Change history table for the SQLite storage (Git already gives it for JSON)
- [ ] Copy data between JSON and SQLite (`python -m task_trail copy …`)
- [ ] Server error messages in the user's language

## Done

- 07/12/2026: three statuses, subtasks, comments and solutions, done tasks in
  `done/<year>.jsonl`, P1–P3/P4+ priorities with reorder, select mode for bulk
  changes, SQLite storage, test mode, nine languages, one-minute undo, restore
  points, automatic `data/` folder
- 04/12/2026: first version (JSON Lines backlog, local server, tests, CI)

# Roadmap

What comes next for Task Trail. Tick a box in the same pull request that
finishes the item. Ideas from users are welcome: open an issue.

## 0.1.0: first public version (11 December 2026)

- [x] Test the app locally and start using it for real tasks
- [x] Update the demo data to show every feature
- [x] Merge `dev` into `main` and tag `v0.1.0`
- [ ] Create the public GitHub repository and push `main`, `dev` and the tag
- [ ] Publish the release on GitHub and check that CI passes
- [ ] Add Task Trail to the profile README (`mike-lima-uno/mike-lima-uno`)
- [ ] Share the project with the IBB FIAE course and collect ideas
- [ ] Review the whole code base together, file by file

## 0.2.0: next improvements

### Reuse the open browser tab

Today every start opens a new tab, even when one is already open. The plan:

- [ ] The page asks the server "are you there?" every few seconds
      (`GET /api/ping`, which also returns an id of the running server)
- [ ] When the server is started again, it waits about two seconds for a page
      that is already open. If one answers, it does not open a new tab, and
      the page reloads itself because the server id changed
- [ ] If Task Trail is already running when `start.bat` is used again, say so
      and bring the open page up to date instead of failing on the busy port

A web page cannot reach into other tabs, and Python cannot focus a browser
tab, so the open page has to make contact itself.

### A screen to manage restore points

The first page with its own address, as a way to learn how routes work:

- [ ] **Routes, explained first**: the difference between the routes of the
      page (what the browser shows at `/` and at `/restore-points`) and the
      routes of the API (what the server does at `/api/...`)
- [ ] The ☰ menu gets "Manage restore points", which opens
      `/restore-points`; the browser's back button returns to the tasks
- [ ] The server answers `/restore-points` with the same page, and the page
      decides which screen to show (a small router in `app.js`)
- [ ] The screen lists the restore points one per row, with the same hover
      as the task list: date and time, number of tasks, note
- [ ] Clicking a row shows two actions: **Restore** and **Delete**. Both ask
      for confirmation and say that the action cannot be undone in the app
- [ ] New API route `DELETE /api/restore-points/<name>`, with tests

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
- [ ] Demo dates relative to today, so the demo never looks outdated

## Done

- 11/12/2026: version 0.1.0 (see [CHANGELOG.md](CHANGELOG.md))
- 07/12/2026: three statuses, subtasks, comments and solutions, done tasks in
  `done/<year>.jsonl`, P1–P3/P4+ priorities with reorder, select mode for bulk
  changes, SQLite storage, test mode, nine languages, one-minute undo, restore
  points, automatic `data/` folder
- 04/12/2026: first version (JSON Lines backlog, local server, tests, CI)

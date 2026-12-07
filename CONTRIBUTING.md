# Contributing

Thanks for your interest in improving Task Trail! Contributions are welcome:
bug reports, ideas, translations and code. Beginner questions are welcome too.

## Before you start

- Check the existing issues and pull requests before opening a new one.
- Look at [ROADMAP.md](ROADMAP.md) to see what is planned.
- For a significant change, open an issue first to discuss the proposal.
- Keep contributions focused; unrelated changes belong in separate pull requests.
- Keep the idea of the project in mind: local, private, simple, and no
  dependencies beyond the Python standard library.

## Reporting a bug

- Search existing issues to avoid creating a duplicate.
- Include clear steps to reproduce the problem.
- Describe what you expected and what actually happened.
- Mention your operating system, Python version, browser, and whether you used
  `--sqlite`.
- Add screenshots if they help, but **take them in test mode**
  (`start.bat --test`) so that no personal tasks are shown.
- **Never attach your own `data/` folder**: it holds your personal tasks.

## Proposing a change

- Fork the repository and create a descriptive branch from `dev`, for example
  `feature/undo-for-bulk-changes` (see [WORKFLOW.md](WORKFLOW.md)).
- Make changes in small, focused commits with clear commit messages.
- Write code, comments and documentation in English.
- Follow PEP 8 and PEP 257; `ruff check .` must pass (see [docs/ruff.md](docs/ruff.md)).
- Add or update tests in `tests/` and run `python -m unittest` before pushing.
  Store changes are tested against both backends, JSON and SQLite.
- Avoid adding dependencies unless the change truly needs them.
- Update the README and the docs when behavior or setup changes.
- For a change in the page, try it in test mode, in light and dark mode, and on
  a narrow window.

## Translations

All interface text is in [`app/i18n.js`](app/i18n.js). To correct a word, edit
the text between the quotes and keep the keys and the `${...}` placeholders as
they are. If you prefer not to touch the code, open an issue with the language,
the current text and the text you suggest. Details are in the README section
"Help with translations".

## Submitting a pull request

- Push your branch to your fork and open a pull request against the **`dev`**
  branch (not `main`).
- Explain the problem and the solution in the pull request description.
- Link related issues using GitHub's closing keywords when appropriate.
- Include the test steps and, for visible changes, screenshots from test mode.
- Keep the pull request limited to the agreed scope.
- Respond respectfully to review feedback and update your branch as needed.
- A maintainer may request changes before merging.

## Community

- Be respectful, constructive, and welcoming in discussions.
- Focus feedback on the work, not the person.
- Assume good intent and help keep the project friendly for everyone.

# Contributing to local-offload

Thanks for your interest. This is a small, early project, so short issues and focused pull requests work best.

## Ways to help

- **Report a bug** with the [bug report form](https://github.com/rhaveen-sa/local-offload/issues/new?template=bug_report.yml). Include the exact command and its output.
- **Suggest a tool or an option** with the [feature request form](https://github.com/rhaveen-sa/local-offload/issues/new?template=feature_request.yml). The most useful ideas describe an agent loop you saw that wastes turns.
- **Send a pull request.** For anything larger than a small fix, open an issue first so we can agree on the approach.

## Development setup

```bash
git clone https://github.com/rhaveen-sa/local-offload && cd local-offload
python -m venv .venv && source .venv/bin/activate
pip install -e '.[page,dev]'
playwright install chromium
```

## Checks

Run these before you open a pull request. CI runs the same ones.

```bash
ruff check .                         # lint
python -m unittest discover -s tests # tests; verify-page tests skip without Playwright
mkdocs build --strict                # docs, if you changed them (pip install -e '.[docs]')
```

## Guidelines

- **Keep output short.** The point of every tool is to give the agent one short answer. The first word is the verdict (`OK`, `TIMEOUT`, `PASS`, `FAIL`), details appear only on failure, and exit codes mean 0 success, 1 condition not met, 2 error.
- **Keep dependencies small.** `wait-until` uses the standard library only. New dependencies go into an optional extra.
- **Add tests** for new behaviour, in `tests/`, using `unittest`.
- **Update the docs** in `docs/` and the `[Unreleased]` section of `CHANGELOG.md`.
- **Never commit private data**: agent logs, training samples, personal paths, `.env` files or model weights. `.gitignore` covers the usual places; check `git status` before you commit.

## Pull requests

1. Fork the repository and create a branch from `main`.
2. Make your change, with tests and docs.
3. Run the checks above.
4. Open a pull request and fill in the template.

By contributing, you agree that your contributions are licensed under the [Apache License 2.0](https://github.com/rhaveen-sa/local-offload/blob/main/LICENSE).

## Code of Conduct

This project follows the [Contributor Covenant](https://github.com/rhaveen-sa/local-offload/blob/main/CODE_OF_CONDUCT.md). By taking part, you agree to follow it.

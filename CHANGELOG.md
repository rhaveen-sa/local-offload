# Changelog

All notable changes to this project are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html). Until 1.0, minor versions may change command line options.

## [Unreleased]

### Added

- Documentation site on GitHub Pages (MkDocs Material), with architecture diagrams.
- CI on GitHub Actions: lint with Ruff, tests on Python 3.10 to 3.13, `verify-page` tests with Chromium, docs build.
- CONTRIBUTING, CODE_OF_CONDUCT (Contributor Covenant 2.1), SECURITY, issue and pull request templates.

## [0.1.0] - 2026-12-09

### Added

- `wait-until`: poll a command, URL, port or file locally and report once.
- `verify-page`: check a page with Playwright (text, selectors, console errors, failed requests, pixel diff) and save a small screenshot only on failure.
- `local-offload` Claude Code skill that tells the agent to use both tools instead of polling and screenshot loops.

[Unreleased]: https://github.com/rhaveen-sa/local-offload/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/rhaveen-sa/local-offload/releases/tag/v0.1.0

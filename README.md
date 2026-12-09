# local-offload

Offload repeated, low-reasoning coding-agent jobs to small local tools, so the cloud model spends its tokens on real thinking.

## Why

Every tool call an agent makes is a full model turn, and each turn re-sends the whole conversation. In one developer's Claude Code logs over 60 days, turns spent on **wait-and-check loops** (sleep, status, health checks, CI or deploy polling) cost about **9.6%** of all tokens, and turns spent on **screen work** (screenshots, waits, clicks, page loads) about **16%**. Most of those turns ask questions a script can answer: is it done yet, did the page load, is the text there, were there console errors. These tools answer them locally, in one call, with one short line of output.

## Tools

| Tool | Replaces | Needs |
|---|---|---|
| `wait-until` | `sleep N && check` loops | Python 3.10+ only |
| `verify-page` | screenshot, look, wait, screenshot | Playwright + Chromium, Pillow |

Next: `reduce`, a small local model (1 to 2B, trained with Distil Labs) that shrinks long command, test and log output to the lines the agent needs.

## Install

One command sets up the CLIs and the agent rules for every agent it finds:

```bash
git clone https://github.com/rhaveen-sa/local-offload && cd local-offload
scripts/install.sh               # needs uv or pipx
scripts/install.sh --uninstall   # undo
```

Manual install:

```bash
git clone https://github.com/rhaveen-sa/local-offload && cd local-offload
pip install -e .                 # wait-until
pip install -e '.[page]'         # also verify-page
playwright install chromium      # once, for verify-page
```

## wait-until

Polls a command, URL, port or file and prints once: `OK`, or `TIMEOUT` with the last 15 lines of output.

```bash
wait-until --url http://localhost:3000 --contains "Welcome" --timeout 120
wait-until --port 5432 --timeout 60
wait-until --file dist/index.html --timeout 300
wait-until --cmd "gh run view 123 --json status -q .status" --until-regex "^completed$" --interval 15 --timeout 1800
```

Options: `--interval` (default 5 s), `--backoff` (multiply the interval after each try), `--max-interval`, `--timeout` (default 900 s), `--attempt-timeout`. Exit codes: 0 met, 1 timeout, 2 bad arguments.

## verify-page

Loads a page in headless Chromium and checks it. It prints one line, and saves a small screenshot (max 800 px wide) only when a check fails.

```bash
verify-page --url http://localhost:3000 --wait-for-text "Dashboard" --selector nav \
  --no-console-errors --no-failed-requests --screenshot-on-fail /tmp/verify-fail.png
# verify-page FAIL · http://localhost:3000 · load=ok, text:Dashboard=ok, selector:nav=ok, no_console_errors=FAIL · console_errors=1: boom · screenshot=/tmp/verify-fail.png · 2.7s

verify-page --url http://localhost:3000/pricing --baseline baselines/pricing.png --max-diff-pct 0.5
```

The first run with `--baseline` creates the baseline image. `--json` prints the full result. Exit codes: 0 pass, 1 a check failed, 2 error.

## Use with any agent

The rules live in [AGENTS.md](AGENTS.md): wait with `wait-until`, check pages with `verify-page`,
filter long command output, and start a fresh session with a handoff note once the context passes
about 150k tokens. They are plain text, so any agent can follow them.

`scripts/install.sh` adds them as a marked block (`<!-- local-offload start/end -->`) to the global
instructions file of each agent it finds, after a backup to `~/local-offload-backups/<time>/`:

| Agent | File |
|---|---|
| Claude Code (CLI and desktop) | `~/.claude/CLAUDE.md`, plus the skill link `~/.claude/skills/local-offload` |
| Codex | `~/.codex/AGENTS.md` |
| Gemini CLI, Antigravity | `~/.gemini/GEMINI.md` |

Agents that are not installed are skipped. For another agent, paste the rules block from
`AGENTS.md` into its instructions file. For one project only, copy `AGENTS.md` into the repo.

For long command output, rule-based filters such as [snip](https://github.com/edouard-claude/snip)
and [rtk](https://github.com/rtk-ai/rtk) already work well; local-offload does not duplicate them.
Parked ideas are in [docs/ideas.md](docs/ideas.md).

## Tests

```bash
python -m unittest discover -s tests
```

The `verify-page` tests are skipped when Playwright is not installed.

## Status

Early experiment. Apache-2.0.

# local-offload

[![CI](https://github.com/rhaveen-sa/local-offload/actions/workflows/ci.yml/badge.svg)](https://github.com/rhaveen-sa/local-offload/actions/workflows/ci.yml)
[![Docs](https://github.com/rhaveen-sa/local-offload/actions/workflows/docs.yml/badge.svg)](https://rhaveen-sa.github.io/local-offload/)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![Status: early](https://img.shields.io/badge/status-early%20experiment-orange.svg)

**Small local tools that do the boring parts of a coding agent's job, so the cloud model spends its tokens on thinking.**

A coding agent such as Claude Code pays for every tool call with a full model turn, and each turn re-sends the whole conversation. Waiting for a build, checking that a page loaded, and reading 2,000 lines of test output are not hard problems, but they are expensive ones. local-offload moves that work to your own machine: plain scripts where a script is enough, and a small local model where some judgement is needed.

📖 **Docs:** <https://rhaveen-sa.github.io/local-offload/>

## Why

We measured one developer's Claude Code logs:

| Kind of work | Share of turn cost | What local-offload does |
|---|---|---|
| Wait-and-check loops and screen checks (sleep, poll, screenshot, look again) | about **25%** | `wait-until` and `verify-page` answer in one call, with one line of output |
| Long command, test, log and web output | about **22%** | `reduce` keeps only the lines the agent needs. Claude used about **16%** of those lines. |

These are numbers from one person's logs, not a benchmark. Your mix will differ, and the [docs](https://rhaveen-sa.github.io/local-offload/why/) explain how we counted.

## How it works

```mermaid
flowchart LR
    A["Coding agent<br/>(Claude Code)"] -- "skill tells it which tool to use" --> S{{"local-offload skill"}}
    S --> W["wait-until<br/>poll a command, URL, port or file"]
    S --> V["verify-page<br/>headless Chromium checks"]
    S --> R["reduce<br/>small local model, about 2B"]
    W -- "OK / TIMEOUT + last lines" --> A
    V -- "PASS / FAIL + screenshot only on failure" --> A
    R -- "the lines that matter" --> A
    subgraph local["Your machine: no tokens, nothing leaves it"]
        W
        V
        R
    end
```

1. The **skill** (`skills/local-offload/SKILL.md`) tells the agent when to call a local tool instead of looping or reading raw output.
2. The **tools** run on your machine and print a short result.
3. The agent gets one line back instead of ten turns or ten thousand tokens.

More detail is in [Architecture](https://rhaveen-sa.github.io/local-offload/architecture/).

## Tools

| Tool | Replaces | Needs | Status |
|---|---|---|---|
| [`wait-until`](https://rhaveen-sa.github.io/local-offload/tools/wait-until/) | `sleep N && check` loops | Python 3.10+ only | ✅ available |
| [`verify-page`](https://rhaveen-sa.github.io/local-offload/tools/verify-page/) | screenshot, look, wait, screenshot | Playwright + Chromium, Pillow | ✅ available |
| [`reduce`](https://rhaveen-sa.github.io/local-offload/tools/reduce/) | reading long command, test, log and web output | a small local model (about 2B, trained with Distil Labs) | 🧪 in training |

## Quick start

```bash
git clone https://github.com/rhaveen-sa/local-offload && cd local-offload
pip install -e .                 # wait-until
pip install -e '.[page]'         # also verify-page
playwright install chromium      # once, for verify-page
```

```bash
wait-until --url http://localhost:3000 --contains "Welcome" --timeout 120
# wait-until OK: GET http://localhost:3000 returns 200 and contains 'Welcome' | 10.2s, 3 attempt(s)

verify-page --url http://localhost:3000 --wait-for-text "Dashboard" --no-console-errors \
  --screenshot-on-fail /tmp/verify-fail.png
# verify-page PASS · http://localhost:3000 · load=ok, text:Dashboard=ok, no_console_errors=ok · 1.9s
```

Then give the skill to Claude Code:

```bash
cp -r skills/local-offload ~/.claude/skills/      # or your project's .claude/skills/
```

## wait-until

Polls a command, URL, port or file and prints once: `OK`, or `TIMEOUT` with the last 15 lines of output.

```bash
wait-until --port 5432 --timeout 60
wait-until --file dist/index.html --timeout 300
wait-until --cmd "gh run view 123 --json status -q .status" --until-regex "^completed$" --interval 15 --timeout 1800
```

Options: `--interval` (default 5 s), `--backoff` (multiply the interval after each try), `--max-interval`, `--timeout` (default 900 s), `--attempt-timeout`. Exit codes: 0 met, 1 timeout, 2 bad arguments.

## verify-page

Loads a page in headless Chromium and checks it. It prints one line, and saves a small screenshot (at most 800 px wide) only when a check fails.

```bash
verify-page --url http://localhost:3000 --wait-for-text "Dashboard" --selector nav \
  --no-console-errors --no-failed-requests --screenshot-on-fail /tmp/verify-fail.png
verify-page --url http://localhost:3000/pricing --baseline baselines/pricing.png --max-diff-pct 0.5
```

The first run with `--baseline` creates the baseline image. `--json` prints the full result. Exit codes: 0 pass, 1 a check failed, 2 error.

## reduce (in training)

`reduce` takes long tool output and returns only the lines the agent needs for its task: the failing test and its traceback, the error in a build log, the paragraph of a web page that answers the question. It runs a small model (about 2B parameters) on your machine, so private output never leaves it. The model is being trained with [Distil Labs](https://www.distillabs.ai/) on labelled examples of what Claude actually used. See the [reduce page](https://rhaveen-sa.github.io/local-offload/tools/reduce/) for the plan.

## Privacy

Everything runs locally. The tools make no network calls except the ones you ask for (the URL you poll or the page you check). Training data is never committed to this repository; `data/` and model files are in `.gitignore`.

## Contributing

Bug reports, ideas and pull requests are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md), and please follow the [Code of Conduct](CODE_OF_CONDUCT.md). Security issues go through [SECURITY.md](SECURITY.md), not public issues.

## License

[Apache-2.0](LICENSE)

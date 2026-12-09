---
name: local-offload
description: Use local tools and short-session habits instead of spending model turns on waiting and on screenshot checks. Use when you are about to poll (sleep then check a status, a URL, a port, a file, a CI or deploy run), or about to take a screenshot to see whether a page loaded, shows some text or element, or has console errors.
---

# local-offload

Every tool call costs a full model turn, and each turn re-sends the whole conversation. A loop of
"sleep, check, sleep, check" or "screenshot, look, wait, screenshot" can cost more than the real
work. These two commands do the loop locally and return one short line.

## Waiting: use `wait-until`, never a sleep loop

Call it once, with a timeout. It polls on its own and prints `OK`, or `TIMEOUT` with the last lines
of output.

```bash
wait-until --url http://localhost:3000 --contains "Welcome" --timeout 120
wait-until --port 5432 --timeout 60
wait-until --file dist/index.html --timeout 300
wait-until --cmd "gh run view 123 --json status -q .status" --until-regex "^completed$" --interval 15 --timeout 1800
wait-until --cmd "curl -s localhost:8000/health" --until-regex '"ok"' --interval 2 --backoff 1.5
```

- Exit code 0 means the condition was met, 1 a timeout, 2 bad arguments.
- Run long waits in the background if your harness supports it, and do other work meanwhile.
- Do not write `sleep N && check` yourself, and do not call the check again turn after turn.

## Checking a page: use `verify-page`, not screenshots

```bash
verify-page --url http://localhost:3000 --wait-for-text "Dashboard" --selector "nav" \
  --no-console-errors --no-failed-requests --screenshot-on-fail /tmp/verify-fail.png
verify-page --url http://localhost:3000/pricing --baseline baselines/pricing.png --max-diff-pct 0.5
```

It prints one line: `PASS` or `FAIL`, each check, the console error count with the first three
messages, failed requests, the pixel diff, and a screenshot path only when a check failed.

- Use it for: did the page load, is this text or element visible, any console errors or failed
  requests, did the layout change against a baseline (the first run creates the baseline).
- Open the screenshot only when it fails and the line does not already tell you why.
- Take your own screenshots only for real visual judgement (design, spacing, colours) or for
  interaction flows that need clicks.

## Long command output

If `snip` or `rtk` is installed, run noisy commands (tests, builds, installs, git) through it.
Otherwise filter yourself, for example `| tail -n 40` or `grep -E "FAIL|Error"`.

## Long sessions

When the context passes about 150k tokens, suggest a fresh session. Write a short handoff note
first: goal, what is done, open items, the exact next command and key file paths.

## When not to use them

- Work that needs reasoning: reading an error and deciding the fix, design review, writing code.
- One-off checks that take a single fast call anyway.

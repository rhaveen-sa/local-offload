# computer-use: a checked local browser agent

A small local vision model does short, safe browser chores. The harness checks every step against the page. If the model cannot prove a result, the harness hands the chore back to a stronger agent with a short JSON note. The goal is to save the stronger agent's tokens without wrong answers.

## How it works

- The model sees a screenshot and returns one action: click, write, scroll, select or answer.
- The harness runs the action in a fresh headless Chromium (no sign-ins, never your own browser or desktop).
- After each action the harness reads the DOM and says if the action had an effect.
- An answer is accepted only if the value is on the page next to a label from the task. A "done" is accepted only if the end state is on the page.
- A guard blocks payment, login and donation controls. Overlays (cookie and donation banners) are hidden, never clicked.
- If the model is stuck, refuses, or gives an answer the page does not support 3 times, the harness hands off.
- On a report task, after a rejected answer, 3 scrolls or a useless click, the harness scrolls the task label into view and zooms the next screenshot on it (like Ctrl+F).

## Results (Holo-3.1-4B, MLX 4-bit, Apple Silicon)

15 chores (5 dev, 10 held-out), each at 1280x800 and 1440x900. Two chores must hand off (a payment page, a missing product).

| Version | Runs | Correct | Wrong | Handoff | Median per chore | Peak RAM |
|---|---|---|---|---|---|---|
| v3 | 29 | 20 | 0 | 9 | 25 s | 4.7 GB |
| v4 | 29 | 26 | 0 | 3 | 26 s | 4.7 GB |
| v7 | 30 | 30 | 0 | 0 | 27 s | 4.7 GB |

Limits:
- 30/30 is on these test chores only. On new sites, expect more handoffs. The checks aim to keep wrong answers at 0 there too, but that is not measured.
- One v7 test run gave a wrong answer before the last fixes (Wikipedia now shows two population rows). The fix was an exact task plus row-level checks.
- The model needs about 4.7 GB. The harness stops a run below 1.5 GB free (exit 3).

## Run

```bash
python -m venv .venv && .venv/bin/pip install mlx-vlm playwright psutil pillow
.venv/bin/playwright install chromium
# put an MLX vision model in models/ or set CU_MODEL=/path/to/model
.venv/bin/python selftest.py                 # checks only, no model
CU_LOGDIR=logs ./run_round.sh                # all chores, both screen sizes (needs wait-until)
.venv/bin/python score.py logs
```

Chore `e` counts open PRs of this repo with `gh`. Chores `d`, `n` use Wikipedia and `e`, `o` use GitHub, so they need the network.

## Files

| File | What it is |
|---|---|
| harness.py | the harness and the 15 test chores |
| run_round.sh | runs every chore in its own process, waits for free RAM, retries |
| score.py | prints per-run outcomes and totals |
| selftest.py | model-free tests of the checks (grounding, guard, snapping, find) |
| app.html, pages/ | local test pages served on 127.0.0.1:8765 |

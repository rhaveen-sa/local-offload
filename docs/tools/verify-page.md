# verify-page

Loads a page in headless Chromium and checks it without a model looking at screenshots. It answers the questions a browser can answer on its own: did the page load, is this text or element there, were there console errors or failed requests, did the layout change against a baseline.

It prints one line. It saves a screenshot, scaled down to at most 800 px wide, only when a check fails.

## Install

```bash
pip install -e '.[page]'
playwright install chromium
```

## Examples

```bash
verify-page --url http://localhost:3000 --wait-for-text "Dashboard" --selector nav \
  --no-console-errors --no-failed-requests --screenshot-on-fail /tmp/verify-fail.png

# Visual regression: the first run creates the baseline
verify-page --url http://localhost:3000/pricing --baseline baselines/pricing.png --max-diff-pct 0.5
```

## Output

```text
verify-page PASS · http://localhost:3000 · load=ok, text:Dashboard=ok, selector:nav=ok, no_console_errors=ok · 1.9s

verify-page FAIL · http://localhost:3000 · load=ok, text:Dashboard=ok, selector:nav=ok, no_console_errors=FAIL · console_errors=1: boom · screenshot=/tmp/verify-fail.png · 2.7s
```

`--json` prints the full result as JSON instead.

## Options

| Option | Default | Meaning |
|---|---|---|
| `--url` | required | page to load |
| `--wait-for-text TEXT` | | visible text that must appear (repeatable) |
| `--selector CSS` | | CSS selector that must be visible (repeatable) |
| `--no-console-errors` | off | fail on console errors or uncaught page errors |
| `--no-failed-requests` | off | fail on failed requests or HTTP status 400 and up |
| `--timeout` | 30 | seconds per wait |
| `--baseline PNG` | | compare against this image; created if missing |
| `--max-diff-pct` | 1 | allowed share of changed pixels, in percent |
| `--screenshot-on-fail PATH` | | save a small screenshot only if a check fails |
| `--viewport` | 1280x800 | `WIDTHxHEIGHT` |
| `--full-page` | off | screenshots cover the full page |
| `--json` | off | print the full JSON result |

## Exit codes

| Code | Meaning |
|---|---|
| 0 | all checks passed |
| 1 | a check failed |
| 2 | error |

## When to still use real screenshots

`verify-page` does not judge design. Use real screenshots for spacing, colours, layout taste, and for flows that need clicks.

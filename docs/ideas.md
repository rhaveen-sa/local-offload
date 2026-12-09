# Ideas

One list of every idea, with its status. Each new idea needs a 1-day test before any build.

## Built

| Idea | What it does | Date |
|---|---|---|
| `wait-until` | Polls a URL, port, file or command locally and returns one line, instead of sleep-and-check turns. | 2026-12-09 |
| `verify-page` | Checks a page (text, selectors, console errors, failed requests, pixel diff) and returns one PASS/FAIL line, instead of screenshot loops. | 2026-12-09 |
| Agent rules and `scripts/install.sh` | Puts the rules in `AGENTS.md` into the global instructions of each agent found (Claude Code, Codex, Gemini, Antigravity). Backups and `--uninstall`. | 2026-12-09 |

## Proposed, not started

| Idea | What it does | Why |
|---|---|---|
| Local code search | Small local embedding model (for example Semble) answers "where is X in this repo" in one call. | Targets exploration turns (about 6.1% of turn cost) and re-reads of the same files. |
| Tab tidy (no model) | Script lists Chrome tabs, groups them by site, saves old ones to a markdown file and closes them to free RAM. | Rules are enough; frees memory on a 16 GB machine. |
| Commit message writer | Ready-made 1 to 2B local model writes the commit message from the diff. Train with Distil Labs only if it is weak. | About 4.1% of turn cost goes to commit and PR text. |

## Parked

| Idea | Why parked | Date |
|---|---|---|
| Listing gate | Small local model checks new apartment or deal listings against personal rules and German deal-breaker phrases ("befristet", "nur mit WBS", "Tauschwohnung") before any cloud model. Not needed now. | 2026-12-09 |
| Handoff note model | Weak: transcripts are 100k+ tokens, too long for a 2B model on 16 GB. The agent writes the note itself (see `AGENTS.md`). | 2026-12-09 |
| Local screenshot judge | Weak: `verify-page` already covers most checks with fixed rules. | 2026-12-09 |
| "Not the task" screenshot cleaner | Weak: hiding chat previews and other windows needs OCR, layout and task context, too hard for 2B. Presidio Image Redactor covers PII words. | 2026-12-09 |
| "Whose data is it" PII filter | Weak: an allow-list of your own name, email and address does about 80% of it with no model. | 2026-12-09 |

## Declined or stopped

| Idea | Reason | Date |
|---|---|---|
| Trained `reduce` model | Stopped. Teacher evaluations scored 0.60 and 0.55 (target 0.85). snip, rtk and Squeez already filter command output with rules. | 2026-12-09 |
| `doc-gate` (document-type privacy check) | Declined. Classifies a file (payslip, tax letter, ID) before an agent reads it. Not wanted now. | 2026-12-09 |
| Video frame checker | Dropped. Only useful for demo videos. | 2026-12-09 |

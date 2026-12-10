# Ideas

One list of every idea, with its status. Each new idea needs a 1-day test before any build.

Measured usage behind these ideas: [docs/research/session-economics.md](research/session-economics.md). Scripts: `research/`.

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
| Organize: open loops | One local list across Chrome tabs, Downloads, Claude and Codex sessions (later Gmail, GitHub, photos) that says what to finish, learn, keep or move to a holding folder. Never deletes. Reuse AI File Sorter for files and images and a local tab-group extension; build only the cross-source layer. | 2026-12-09 test on the Mac, read-only: Qwen3.5-4B (4-bit) labeled 152 items at 43 per minute, 3.3 GB peak, 0 JSON failures, 76% of 25 spot checks right. Needs a fixed list of 10 to 15 groups (it made 116) and text from PDFs. |
| Shorter sessions (no model) | One session per task, `/clear` after a merge, earlier compaction. | 22 of 130 sessions made 95% of calls; 92% of cost was at more than 150k context (see `docs/research/session-economics.md`). Test: one week, compare the weekly peak. |
| Lean always-on context (no model) | Keep only the MCP servers, skills and plugins a project uses; check the first-call context size. | About 54% of re-sent context is harness: system prompt, tool and skill definitions, MCP instructions. Test: first-call context with the current set vs a minimal one. |
| Commit message writer | Ready-made 1 to 2B local model writes the commit message from the diff. Train with Distil Labs only if it is weak. | About 4.1% of turn cost goes to commit and PR text. |

## Parked

| Idea | Why parked | Date |
|---|---|---|
| Local computer-use agent | Claude hands a whole screen task to a local GUI model (for example Holo3.1-4B, quantized, function calling) through one MCP call and gets one line back. Parked for tokens: screen-tool calls were 2.7% of Claude Code cost in 60 days (203 calls, 11 sessions; mostly checking own localhost or demo pages, which `verify-page` covers). Worth it only for chores Claude never does today because they would cost too much. Similar tools exist: cua MCP, UI-TARS Desktop, Fara-7B. | 2026-12-09 |
| Cold-return gate | A `UserPromptSubmit` hook and a small local classifier catch prompts sent to a cold, large session. Status questions ("is it done, what is pending") are answered on the Mac from the session log and live git or PR state, without waking the session. Not found anywhere: existing tools warn about the cost or keep the cache warm. Parked because the measured ceiling is about 1% of cost: 10 status prompts in 60 days, 2.7M cache-write tokens. | 2026-12-09 |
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

# Agent rules: local-offload

These rules work for any coding agent (Claude Code, Codex, Gemini CLI, Antigravity, Cursor and
others). Each tool call is a full model turn, and each turn re-sends the whole conversation. So
short loops of "wait, check, look" cost far more than they seem.

<!-- rules:start -->
- **Waiting:** run `wait-until` once with a timeout. Do not write `sleep N && check` loops and do
  not re-run a check turn after turn. Examples:
  `wait-until --url http://localhost:3000 --contains "Ready" --timeout 120`,
  `wait-until --port 5432 --timeout 60`,
  `wait-until --cmd "gh run view 123 --json status -q .status" --until-regex "^completed$" --interval 15 --timeout 1800`.
- **Checking a page:** run `verify-page` (text, selectors, console errors, failed requests, pixel
  diff against a baseline). It prints one PASS/FAIL line. Take a screenshot only when it fails and
  the line does not explain why, or for real visual judgement (design, spacing, colour).
  Example: `verify-page --url http://localhost:3000 --wait-for-text "Dashboard" --no-console-errors`.
- **Long command output:** if `snip` or `rtk` is installed, run noisy commands (tests, builds,
  installs, git) through it. Otherwise filter yourself (`| tail -n 40`, `grep -E "FAIL|Error"`).
- **Long sessions:** when the context passes about 150k tokens, suggest a fresh session. Write a
  short handoff note first: goal, what is done, open items, exact next command, key file paths.
<!-- rules:end -->

Exit codes for both tools: 0 met or passed, 1 timeout or failed, 2 bad arguments or error.
Install: `scripts/install.sh`. Undo: `scripts/install.sh --uninstall`.

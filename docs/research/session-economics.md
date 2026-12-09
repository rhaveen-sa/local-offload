# Where the tokens go: 60 days of Claude Code logs

Measured on 2026-12-09 with `research/session_economics.py` and `research/context_composition.py` over the local logs in `~/.claude/projects` (60 days, 130 to 338 session files, about 8,100 main-conversation API calls). Both scripts only read local files and print totals. Costs are weighted with API price ratios (input 1, 5-minute cache write 1.25, 1-hour cache write 2, cache read 0.1, output 5). How the subscription limit weighs cache reads is not public, so the shares are a guide, not a bill.

## Findings

- **Context size is the whole story.** 92% of the weighted cost came from calls made with more than 150k tokens of context. The mean context per call was 323k. 22 of 130 sessions went past 150k, and those 22 made 7,670 of 8,112 calls (95%).
- **What fills that context** (share of re-sent tokens, after removing the log-only `prompt_snapshot` rows):
  - harness: system prompt, tool and skill definitions, MCP instructions, deferred-tool lists, environment notes: about 54%
  - tool results: about 25% (Bash and Read lead; each result is re-read about 160 times before compaction)
  - tool call inputs: about 12% (mostly Bash commands and heredocs, then Write)
  - the conversation itself (typed prompts and Claude's replies): about 9%
- **Cold returns are small.** Cache rewrites after more than 60 minutes idle were 7.5% of cost, and after 5 to 60 minutes another 7.5%. After removing duplicate session files, 49 prompts came after more than an hour idle: 10 status questions, 10 short approvals, 21 follow-ups, 3 new tasks, 5 retries after an error.
- **Most main-conversation cache writes used the 5-minute TTL** (96M tokens vs 25M at 1 hour), though a subscription defaults to 1 hour. Forcing 1 hour (`promptCacheTtl`) is not a clear win: it would make the frequent short-gap writes 60% dearer.

- **Screen work is small in Claude Code.** Calls that used a browser or computer tool were 2.7% of cost (203 calls in 11 sessions): mostly the person's own localhost and demo pages, then LinkedIn and shopping. Measured with `research/screen_tasks.py`.

## What this means for local models

A local model can only change what it sees. Output compressors (snip, rtk, Squeez, a trained `reduce`) touch the tool-result share, at most a quarter of the re-sent context. The harness share and the session length are settings and habits, not model tasks.

## Sources

- Prompt cache TTL and settings: https://code.claude.com/docs/en/prompt-caching
- Hooks (a `UserPromptSubmit` hook can block a prompt and show a reason): https://code.claude.com/docs/en/hooks
- Existing cold-cache tools: https://github.com/mediavee/cold-cache-guard, https://github.com/olddonkey/cache-refresher, https://github.com/ww-w-ai/super-token-saver, https://github.com/inevolin/claude-code-usage-analysis
- Existing topic-shift nudge (file paths, no model): https://github.com/nusmql/topic-switch
- Existing context research: SWE-Pruner (https://arxiv.org/abs/2601.16746), Prune4Web (https://arxiv.org/abs/2511.21398), mcprune (https://glama.ai/mcp/servers/hamr0/mcprune)
- Existing session analyzers: ctxprof, tokameter, ccwhy, claude-usage-analyzer

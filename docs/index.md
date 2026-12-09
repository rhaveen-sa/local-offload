# local-offload

**Small local tools that do the boring parts of a coding agent's job, so the cloud model spends its tokens on thinking.**

A coding agent such as Claude Code pays for every tool call with a full model turn, and each turn re-sends the whole conversation. Waiting for a build, checking that a page loaded, and reading 2,000 lines of test output are not hard problems, but they are expensive ones.

local-offload moves that work to your own machine:

- **Plain scripts** where a script is enough: [`wait-until`](tools/wait-until.md) and [`verify-page`](tools/verify-page.md).
- **A small local model** where some judgement is needed: [`reduce`](tools/reduce.md), which keeps only the lines of long output that the agent needs.
- **A Claude Code skill** that tells the agent when to use them: [Use with Claude Code](claude-code.md).

<div class="grid cards" markdown>

- :material-timer-sand: **wait-until**

    Polls a command, URL, port or file and reports once. Replaces `sleep && check` loops.

- :material-web-check: **verify-page**

    Checks a page in headless Chromium. Screenshot only when something fails.

- :material-filter-variant: **reduce** *(in training)*

    A model of about 2B parameters that shrinks long output to the lines that matter.

</div>

## Quick start

```bash
git clone https://github.com/rhaveen-sa/local-offload && cd local-offload
pip install -e .                 # wait-until
pip install -e '.[page]'         # also verify-page
playwright install chromium      # once, for verify-page
cp -r skills/local-offload ~/.claude/skills/
```

```bash
wait-until --port 5432 --timeout 60
# wait-until OK: port 127.0.0.1:5432 accepts connections | 2.0s, 1 attempt(s)
```

## Where to go next

- [Why](why.md): what we measured and where the tokens go.
- [Architecture](architecture.md): how the pieces fit together.
- [Contributing](contributing.md): how to report a bug or send a pull request.

!!! note "Status"
    Early experiment. The two scripts work and have tests. The `reduce` model is being trained.

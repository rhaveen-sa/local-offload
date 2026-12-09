# Architecture

local-offload has three layers: a **skill** that changes what the agent does, **tools** that run locally, and, for `reduce`, a **small model** served on your machine.

```mermaid
flowchart TB
    subgraph cloud["Cloud"]
        M["Cloud model<br/>(Claude)"]
    end
    subgraph machine["Your machine"]
        A["Agent harness<br/>(Claude Code)"]
        S["local-offload skill<br/>SKILL.md"]
        subgraph tools["Tools"]
            W["wait-until<br/>stdlib only"]
            V["verify-page<br/>Playwright + Pillow"]
            R["reduce<br/>CLI"]
        end
        L["Local model server<br/>about 2B, e.g. llama.cpp / MLX"]
    end
    M <-- "short results only" --> A
    S -. "loaded into context; says when to use which tool" .-> A
    A --> W & V & R
    R <--> L
```

## The skill

[`skills/local-offload/SKILL.md`](https://github.com/rhaveen-sa/local-offload/blob/main/skills/local-offload/SKILL.md) is a Claude Code skill. Its description tells the agent to load it when it is about to poll something or take a screenshot to check a page. The body gives the exact commands and the rules: never write a `sleep` loop, open a screenshot only when `verify-page` fails, and keep using real screenshots for design judgement.

The skill is the only part that touches the agent. The tools are ordinary command line programs, so any agent that can run a shell command can use them.

## The tools

Each tool follows the same contract:

- **One call, one short answer.** The tool does the looping or the reading itself.
- **First word is the verdict.** `OK` / `TIMEOUT`, `PASS` / `FAIL`, so the agent can stop reading early.
- **Exit codes mean the same thing.** 0 success, 1 the condition was not met, 2 bad arguments or an error.
- **Details only on failure.** `wait-until` prints the last 15 lines only on timeout; `verify-page` saves a small screenshot only when a check fails.

```mermaid
sequenceDiagram
    participant C as Claude
    participant T as wait-until
    participant J as CI job
    C->>T: wait-until --cmd "gh run view 123 ..." --until-regex ^completed$
    loop every 15 s, locally
        T->>J: check status
        J-->>T: in_progress
    end
    J-->>T: completed
    T-->>C: wait-until OK ... | 312s, 21 attempt(s)
```

Twenty-one checks, one model turn.

## reduce and the local model

`reduce` is different: deciding which lines matter needs some judgement. The plan:

```mermaid
flowchart LR
    O["Long tool output<br/>+ the agent's current task"] --> R["reduce"]
    R --> M["Small local model<br/>about 2B"]
    M --> K["Kept lines<br/>(with line numbers)"]
    K --> C["Agent"]
    R -. "on low confidence or error" .-> F["Fall back to head + tail"]
    F --> C
```

- **Model.** A student model of about 2B parameters, trained with [Distil Labs](https://www.distillabs.ai/) from examples of which output lines Claude actually used. Small enough to run on a 16 GB laptop next to a browser and an editor.
- **Serving.** A local server such as llama.cpp or MLX. Nothing leaves the machine.
- **Safety net.** If the model is not running or is unsure, `reduce` falls back to a plain head-and-tail cut, so the agent never gets less than it would from a simple truncation.

See [reduce](tools/reduce.md) for the current status.

## Repository layout

```text
bin/                 thin launchers that run the tools without installing
src/local_offload/   the tools (one module each)
skills/local-offload the Claude Code skill
tests/               unittest suite; verify-page tests need Playwright
docs/                this site (MkDocs Material)
.github/             CI, docs deploy, issue and PR templates
```

Training data and model weights are never committed. `data/`, `models/`, `*.jsonl`, `*.gguf` and `*.safetensors` are in `.gitignore`.

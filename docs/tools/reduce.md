# reduce (in training)

!!! info "Not released yet"
    `reduce` is being trained. This page describes the plan. Follow the [changelog](../changelog.md) for the release.

## The problem

A failing test run, a build log or a fetched web page can be thousands of lines. The agent reads all of it, pays for all of it, and carries it in context for the rest of the session. In the logs we measured, long output was about 22% of turn cost, and Claude used about 16% of those lines.

## What reduce does

```bash
pytest 2>&1 | reduce --task "fix the failing login test"
```

The interface above is the plan and may change. `reduce` takes the output and the agent's current task, and returns only the lines that matter for that task, with their original line numbers so the agent can ask for more context if it needs it.

## The model

- **Size:** about 2B parameters, so it runs on a 16 GB laptop alongside everything else.
- **Training:** with [Distil Labs](https://www.distillabs.ai/), from labelled examples of which output lines Claude actually used. A larger teacher model labels, a small student model learns the one job.
- **Serving:** locally, through a server such as llama.cpp or MLX. Output never leaves your machine.

## Safety net

If the model is not running, times out, or is unsure, `reduce` falls back to a plain head-and-tail cut, so the agent never gets less than a simple truncation would give it.

## Training data

Training examples come from real agent sessions and can contain private code and paths. They are kept out of this repository: `data/`, `*.jsonl` and model weights are in `.gitignore`.

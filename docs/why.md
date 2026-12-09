# Why

## Every tool call is a full turn

When a coding agent runs a tool, the result goes back to the model, and the model reads the whole conversation again before it decides what to do next. Prompt caching makes the re-read cheaper, but long sessions still pay for it on every turn, and the 5-hour usage window on a subscription counts it.

So a loop like this:

```text
sleep 10 && gh run view 123      # turn 1: still running
sleep 10 && gh run view 123      # turn 2: still running
sleep 10 && gh run view 123      # turn 3: completed
```

costs three turns, each re-sending the full context, to learn one bit of information.

## What we measured

We went through one developer's Claude Code logs (about two months of everyday work) and grouped turns by what they were for.

| Kind of work | Share of turn cost |
|---|---|
| Wait-and-check loops: sleep, status, health checks, CI or deploy polling | about 10% |
| Screen work: screenshots, waits, clicks, page loads | about 16% |
| Long command, test, log and web output | about 22% |

For the long output, we then checked which lines Claude went on to use. It used about **16%** of them. The rest was read, paid for, and carried along in context for the rest of the session.

!!! warning "One person's logs"
    These numbers come from one developer's work, not a benchmark. They are here to explain why the project exists. Your mix of work will be different.

## What can move off the cloud model

Most of those turns ask questions that need no reasoning:

- Is it done yet?
- Did the page load? Is this text there? Any console errors?
- Which of these 3,000 lines is the failing test?

The first two are answered exactly by a script. The third needs a bit of judgement about relevance, which a small model trained for that one job can do well. The cloud model keeps the work that needs it: reading the error and deciding the fix.

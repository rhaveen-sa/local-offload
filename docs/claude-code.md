# Use with Claude Code

local-offload ships a [Claude Code skill](https://docs.claude.com/en/docs/claude-code/skills) that tells the agent when to use the tools.

## Install the skill

For all your projects:

```bash
cp -r skills/local-offload ~/.claude/skills/
```

For one project, so everyone on the team gets it:

```bash
mkdir -p .claude/skills && cp -r /path/to/local-offload/skills/local-offload .claude/skills/
```

Make sure `wait-until` and `verify-page` are on your `PATH` (`pip install -e .` puts them there), or call them through `bin/`.

## What it changes

The skill tells Claude to:

- call `wait-until` once with a timeout instead of writing `sleep N && check` loops;
- call `verify-page` instead of taking screenshots to see whether a page loaded or shows some text;
- open the failure screenshot only when `verify-page` fails and the line does not already say why;
- keep using real screenshots for design judgement and click-through flows;
- skip the tools for one-off checks that take a single fast call anyway.

## Other agents

The tools are plain command line programs with short output and meaningful exit codes. Any agent that can run a shell command can use them; copy the rules from `SKILL.md` into that agent's instructions.

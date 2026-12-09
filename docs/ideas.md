# Ideas backlog

Parked ideas. Each one needs a 1-day test before any build.

## Listing gate (parked 2026-12-09, not needed now)

A small local model (about 2B, Q4) checks new apartment or deal listings against personal rules
before any cloud model sees them: rent limit, district, and German deal-breaker phrases that
keyword scripts miss ("befristet", "nur mit WBS", "Tauschwohnung", "keine Anmeldung").
Only matches go on to a cloud model or to the person.

- Why a model: the deal-breakers hide in free text with many phrasings.
- Value: fewer cloud chats for shopping, and personal criteria stay on the machine. Can poll all
  day with `wait-until`.
- Data: 100 to 200 real listings marked "contact" or "skip". Classification task.
- 1-day test: 50 marked listings; ready-made 2B model (no training) against a keyword script.
  Train only if the model wins clearly.

## Handoff note instead of compaction (weak)

A local model reads a long agent transcript and writes a short "where we are" note, so the person
can start a fresh session. Targets re-sent context, the largest cost.

- Weak because: transcripts are 100k+ tokens, too long for a 2B model on 16 GB without chunking,
  and missed details are costly. Few real example notes exist to train on.
- For now the agent writes the note itself (see AGENTS.md).

## Local screenshot judge (weak)

A ready-made small vision model answers "does this page look broken?" after `verify-page`.

- Weak because: `verify-page` already covers most checks with fixed rules. Small extra value.

## Trained `reduce` model (stopped 2026-12-09)

Two teacher evaluations on Distil Labs scored 0.60 and 0.55 (target 0.85). Rule-based tools such as
snip and rtk already filter command output well. Not pursued.

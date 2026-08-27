# Project backlog — work parked for later

Problems found in the **project** while working on something else, and
deliberately postponed. This is not a list of ideas: every entry is a problem that
was observed, with the evidence that showed it.

The evidence is the part that matters. Most of these are found once, inside an
analysis that is not free to repeat, and rediscovering one costs more than writing
it down did.

Status on **2026-08-27**: no entries. The repository has no code yet.

## How it works

Two files, because not everything that slows a person down is a problem with the
project:

| File                | What it holds                                                 | In the repo    |
| ------------------- | ------------------------------------------------------------- | -------------- |
| `backlog.md` (this) | problems in the code, the data, the infrastructure — anyone's | **committed**  |
| `backlog.local.md`  | problems with one machine, one account, one session           | **gitignored** |

**There is one test: if the problem disappears on another computer or another
account, it is personal.** A tool that does not work on this distribution, a temp
file to clean up, an expired credential: personal. A missing test, an incomplete
migration, a wrong secret in production: the project's. When in doubt, ask whether
a colleague reading the entry would find something to do in it.

To create your own: `cp docs/backlog.local.template.md docs/backlog.local.md`.
It is in `.gitignore`, so it stays on your machine.

## Rules

- **No sensitive values.** This file is committed: no credentials, connection
  strings, tokens, or paths to a file that holds them. The *names* of resources and
  secrets are what makes an entry findable and are welcome; their *values* never
  are. If an entry cannot be written without one, it belongs in `backlog.local.md`.
- **Every entry carries its evidence:** what was observed, where, with which
  command or measurement. An entry that only says "should be improved" is not worth
  the space it takes.
- **An entry is deleted when the problem is gone**, not when it was worked around
  once. If it becomes an issue, the entry stays with the number next to it until
  that issue closes.
- **Check here before reporting something as newly found**, so the same problem is
  not raised twice under two descriptions.
- Chapters get added when there are enough entries to need ordering, not before.

## What an entry looks like

```markdown
### A short, concrete title

What was observed, where, and with which command or measurement. Numbers where
there are any: "2,414 messages dropped with no retry, 90.5% of every run", not
"a lot of messages".

**How it was seen:** the command or the query, in full.

**What it costs:** the practical effect today, not the worst-case hypothesis.

**What it would take:** the fix, if it is already clear. If it is not, say so —
that is information too.
```

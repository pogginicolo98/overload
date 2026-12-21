# Project backlog — work parked for later

Problems found in the **project** while working on something else, and
deliberately postponed. This is not a list of ideas: every entry is a problem that
was observed, with the evidence that showed it.

The evidence is the part that matters. Most of these are found once, inside an
analysis that is not free to repeat, and rediscovering one costs more than writing
it down did.

Status on **2026-12-21**: three entries, under § Entries.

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

## Entries

### Django 6.2 LTS, when it is released

D59 kept the server on Django 5.2 LTS (5.2.20) while 6.1.4 is the newest
release, because 6.1 is not a long-term-support line: it ends in December 2027,
and moving to it would mean migrating again within a year.

**How it was seen:** endoflife.date on 2026-12-21 — 5.2 is LTS, supported to
April 2028; 6.0 and 6.1 are not; 6.2 is the next LTS, due in April 2027.

**What it costs:** nothing yet. 5.2 receives security fixes until April 2028,
so the move has a year of room — but it is a feature migration, and leaving it
to the last months means doing it under pressure.

**What it would take:** when 6.2 is out, the check D45 asks for (that it is the
LTS line, and that every dependency declares it — DRF, drf-spectacular,
django-environ, django-stubs), then the upper bound in `pyproject.toml` moves
and the release notes of 6.0, 6.1 and 6.2 are read for what touches this code.

### mypy 2.5 is held back by the stub packages

`uv lock --upgrade` stops at mypy 2.4.1 while 2.5.0 is out, because both
`django-stubs` 6.1.3 and `djangorestframework-stubs` 3.18.2 declare
`mypy<2.5` in their `compatible-mypy` extra.

**How it was seen:** on 2026-12-21, `uv tree --outdated --depth 1` in
`apps/server`, and the `requires_dist` of both packages on PyPI.

**What it costs:** nothing that is measurable: the type check runs on a version
one minor behind, which the stubs are tested against.

**What it would take:** a release of both stub packages that widens the range;
then `uv lock --upgrade` and the server gate. Nothing to do by hand before that.

### A generated `DJANGO_SECRET_KEY` can break `docker compose`

The setup instructions in `apps/server/AGENTS.md` generate the key with
`django.core.management.utils.get_random_secret_key()`, whose alphabet includes
`$`. Docker Compose reads `.env` to interpolate `compose.yaml`, and treats a `$`
inside any value there as the start of a variable reference.

**How it was seen:** on 2026-12-21, `docker compose up -d --wait db` printed
six warnings that a variable named after a fragment of the key "is not set",
with a key generated by those instructions.

**What it costs:** today, warnings that look alarming and leak a fragment of
the key to the terminal. Compose does not use the key, so nothing breaks — but
the same `$` in `POSTGRES_PASSWORD`, which Compose does use, would silently
change the password the container is created with. And django-environ treats a
value that *starts* with `$` as a reference to another variable.

**What it would take:** generating the key from an alphabet without `$` — for
example `secrets.token_urlsafe(50)` — or quoting the value in `.env` with
single quotes, which Compose does not interpolate; then a line in `.env.example`
saying which. Worth checking first which of the two django-environ reads back
unchanged.

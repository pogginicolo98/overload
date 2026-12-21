# Project backlog — work parked for later

Problems found in the **project** while working on something else, and
deliberately postponed. This is not a list of ideas: every entry is a problem that
was observed, with the evidence that showed it.

The evidence is the part that matters. Most of these are found once, inside an
analysis that is not free to repeat, and rediscovering one costs more than writing
it down did.

Status on **2026-12-21**: eight entries, under § Entries.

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

### pnpm 12, once Dependabot can run it

D60 moved pnpm to 11.29.1 and not to 12.30.1, because a project that pins a
pnpm 12 other than the one baked into Dependabot's updater image makes every
npm job of Dependabot fail while downloading it.

**How it was seen:** dependabot/dependabot-core#17187, open on 2026-12-21,
reported on 12.10.1 with every job ending `unknown_error`; the updater's
`npm_and_yarn/Dockerfile` bakes `PNPM_VERSION=12.22.0`.

**What it costs:** nothing yet. pnpm 11 is maintained, and its releases keep
arriving through `packageManager` by hand.

**What it would take:** #17187 closed, then `packageManager` to the newest 12,
the lock file regenerated, and the whole web gate — plus one Dependabot run
seen to succeed before the change is called done.

### Four alerts dismissed while workbox-build holds glob at 11

D61 dismissed the alerts on glob (`<=14.0.5` and `>=9.0.0 <13.0.7`) and
minimatch (`>=7.0.0 <11.0.1` and `>=7.4.0 <=11.0.7`), all moderate, as a
tolerable risk: workbox-build 7.4.1 declares `glob ^11.0.1` and runs it at build
time, on this repository's own files and patterns.

**How it was seen:** on 2026-12-21, `pnpm audit` after a fresh resolution of the
lock file, with every path running through
`vite-plugin-pwa > workbox-build > glob`.

**What it costs:** nothing reachable. The cost is that the reasoning has to stay
true: a build that ever globbed paths from outside the repository would make
these real.

**What it would take:** a workbox-build release on glob 13.0.7 or later, which
the monthly update brings on its own. Then this entry goes, and nothing else
does: dismissed alerts do not reopen when the version moves past them.

### The icons are precached, though the configuration says they are not

`vite.config.ts` restricts Workbox to `globPatterns: ["**/*.{js,css,html}"]`,
with a comment saying the icons are deliberately left out, and
`apps/web/AGENTS.md` says the same. The built service worker precaches
`icon-192.png` and `icon-512.png` all the same: vite-plugin-pwa adds the icons
of the web manifest on its own, through `includeManifestIcons`, which defaults
to true.

**How it was seen:** on 2026-12-21, `pnpm run service-worker --verbose` lists
seven precached files, the two icons among them — on `master` before the
upgrade of D60 as well as after it.

**What it costs:** the icons are downloaded on whatever connection the install
happens over, which is the trade the comment rejects — 74 KiB today, after
the icons were regenerated, rather than the 187 KiB that comment was written
against.

**What it would take:** `includeManifestIcons: false` in the plugin's options,
and `scripts/check-service-worker.mjs` extended to require that no icon is in
the list, so that the decision is checked rather than written down twice.

### TypeScript 7

D62 moved the client to TypeScript `~6.0.3` while 7.1.2 is `latest` on npm.
TypeScript 7 no longer ships the JavaScript compiler API, and two tools here are
built on it.

**How it was seen:** on 2026-12-21, `typescript-eslint` 8.76.0 declares
`typescript >=4.8.4 <6.1.0` in every package, and `openapi-typescript` 7.13.0
(February 2026) declares `^5.x` and builds `schema.d.ts` with `ts.factory`.
openapi-ts/openapi-typescript#2872, "Support TypeScript 6 and 7 without a
runtime compiler dependency", is open.

**What it costs:** a type check slower than 7's native compiler, which on a
client this size is not measurable.

**What it would take:** `typescript-eslint` accepting 7 as `typescript` — not
the experimental backend that runs it beside 6 — and either a release of
`openapi-typescript` with #2872 or a generator that does not use the compiler at
run time. Then the `openapi-typescript` exception of D62 is re-checked, and the
tilde moves.

### Two declared peer exceptions, to remove when upstream catches up

`pnpm-workspace.yaml` declares two unmet peer ranges (D62), and nothing removes
them when they stop being needed: `eslint-plugin-jsx-a11y>eslint` and
`openapi-typescript>typescript`.

**How it was seen:** on 2026-12-21, `eslint-plugin-jsx-a11y` 6.10.2 declares
ESLint up to 9 (pull requests #1077, #1079 and #1081 add 10), and
`openapi-typescript` 7.13.0 declares TypeScript `^5.x`.

**What it costs:** nothing while the checks behind them hold. Left in place
after upstream widens its range, an exception reads as a decision still in force
when it is only a leftover.

**What it would take:** for each, a release that declares the version this
project runs; then the line goes from `peerDependencyRules`, and
`pnpm peers check` confirms the range is met on its own.

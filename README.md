# Overload

A training suite for the gym. It tracks workouts — sessions, exercises, sets,
load, reps, RIR — and runs the exercise and rest timers that belong next to that
data. Built for its author and a small group of friends, each with their own
account and their own private training log. It is used mostly from a phone, so
the web UI is mobile-first and native apps are planned on the same backend.

> **Status: it signs you in, and nothing else yet.** `apps/server` holds the
> user model, the exercise catalog and the API's first endpoints; `apps/web` is
> a login page against them. None of the training log exists, and much of this repository is still the
> decisions that shape the project. Working with an AI coding agent? Start from
> `AGENTS.md`.

## Layout

A single repository for every part of the product:

| Path          | What                        | Stack              |
| ------------- | --------------------------- | ------------------ |
| `apps/server` | backend REST API            | Django + DRF       |
| `apps/web`    | web UI, mobile-first        | React + TypeScript |
| `apps/mobile` | Android app, built second   | React Native       |

One backend serves all the clients through a versioned REST API, and the clients
ship in Italian and English. `apps/server` and `apps/web` exist; each part
arrives with its own setup instructions in its own `AGENTS.md`.

## Documents

| File                             | What                                                  |
| -------------------------------- | ----------------------------------------------------- |
| `AGENTS.md`                      | conventions and rules, for agents and humans alike    |
| `apps/server/AGENTS.md`          | the backend: commands, stack, layout, traps           |
| `apps/web/AGENTS.md`             | the web client: the same, for the browser             |
| `docs/decisions.md`              | why the project is set up the way it is, append-only  |
| `docs/domain-model.md`           | the data the product is about, and its invariants     |
| `docs/backlog.md`                | known work parked for later, with the evidence for it |
| `docs/backlog.local.template.md` | template for a personal, gitignored backlog           |

## Contributing

**This is a personal project and is not looking for contributions yet.** It is
public for what a public repository gets from the platform, not as an invitation —
so please don't spend an evening on a pull request nobody asked for. That will
change when the project is worth someone else's time.

The workflow it follows internally: work is tracked in GitHub Issues; branch from
`master` as `<category>/<issue>-<slug>`, open a PR whose title describes the change
and whose body closes the issue, then squash & merge. The full workflow and the
naming conventions are in `AGENTS.md`.

## License

[GNU Affero General Public License v3.0 or later](LICENSE) — Copyright © 2026
Nicolò Poggi.

Anyone may use, study, modify and self-host it. Running a modified version as a
service for other people means offering them its source.

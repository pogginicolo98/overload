# Overload

A training suite for the gym. It tracks workouts — sessions, exercises, sets,
load, reps, RIR — and runs the exercise and rest timers that belong next to that
data. Built for its author and a small group of friends, each with their own
account and their own set of enabled features. It is used mostly from a phone, so
the web UI is mobile-first and native apps are planned on the same backend.

> **Status: no code yet.** This repository currently holds the decisions that
> shape the project. Working with an AI coding agent? Start from `AGENTS.md`.

## Planned layout

A single repository for every part of the product:

| Path          | What                        | Stack              |
| ------------- | --------------------------- | ------------------ |
| `apps/server` | backend REST API            | Django + DRF       |
| `apps/web`    | web UI, mobile-first        | React + TypeScript |
| `apps/mobile` | Android app, built second   | React Native       |

One backend serves all the clients through a versioned REST API, and the clients
ship in Italian and English. Nothing under `apps/` exists yet; each part arrives
with its own setup instructions.

## Documents

| File                             | What                                                  |
| -------------------------------- | ----------------------------------------------------- |
| `AGENTS.md`                      | conventions and rules, for agents and humans alike    |
| `docs/decisions.md`              | why the project is set up the way it is, append-only  |
| `docs/domain-model.md`           | the data the product is about, and its invariants     |
| `docs/backlog.md`                | known work parked for later, with the evidence for it |
| `docs/backlog.local.template.md` | template for a personal, gitignored backlog           |

## Contributing

Work is tracked in GitHub Issues: branch from `master` as
`<category>/<issue>-<slug>`, open a PR whose title describes the change and whose
body closes the issue, then squash & merge. The full workflow and the naming conventions are in `AGENTS.md`.

## License

[GNU Affero General Public License v3.0 or later](LICENSE) — Copyright © 2026
Nicolò Poggi.

Anyone may use, study, modify and self-host it. Running a modified version as a
service for other people means offering them its source.

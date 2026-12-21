# Overload — agent guidelines

Rules and conventions for this repository, written for AI coding agents (Claude
Code, Codex, and others) and equally binding on a human contributor. `CLAUDE.md`
imports this file rather than repeating it, so there is one source of truth.

**Two of the three applications exist.** `apps/server` holds the user model, the
exercise catalog and the API's first endpoints; `apps/web` signs in against
them. `apps/mobile` does
not exist, and everything else here is a decision taken and not yet built. Each
application carries an `AGENTS.md` of its own. The reasoning behind every
decision is in `docs/decisions.md`; read it before reopening a settled
trade-off.

## What this repo is

Overload is a training suite for the gym. Its core is workout tracking —
sessions, exercises, sets, load, reps, RIR — replacing the weekly Markdown notes
its author kept in a note-taking app. The second piece is the exercise and rest
timers that belong next to that data instead of in a separate app.

It is used mostly from a phone, so the web UI is mobile-first and native apps are
planned on the same backend. It is built for its author first, then for a small
group of friends: each person gets their own account, and everything in it is
theirs alone. What differs between two people is their data and the preferences
on their profile, not the set of features they are given — there are no
per-profile feature flags, and D12 says why.

Correctness and history matter more than breadth of features. The reason the
product exists is being able to look back at what was actually done, and how it
progressed.

## Structure

Everything that exists today:

| Path                               | What                                                |
| ---------------------------------- | --------------------------------------------------- |
| `AGENTS.md`, `CLAUDE.md`           | this file, and the three-line import of it          |
| `README.md`                        | the human entry point                               |
| `LICENSE`                          | AGPL-3.0-or-later                                   |
| `apps/server/`                     | the backend REST API — see its own `AGENTS.md`      |
| `apps/web/`                        | the browser client — see its own `AGENTS.md`        |
| `specs/api-v1.yml`                 | the generated API contract, compared by CI          |
| `assets/`                          | the palette and the icon art every client derives from |
| `tools/`                           | one-off scripts, run by hand, shipped to nobody     |
| `package.json`, `pnpm-workspace.yaml` | the JavaScript workspace and one lock file (D33)  |
| `.nvmrc`                           | the Node line every workspace runs on               |
| `docs/decisions.md`                | why the project is set up this way — append-only    |
| `docs/domain-model.md`             | the shape of the data and the invariants it keeps   |
| `docs/backlog.md`                  | project work parked for later, committed            |
| `docs/backlog.local.template.md`   | template for the personal backlog, which is ignored |
| `.github/pull_request_template.md` | what a pull request body has to answer              |
| `.github/workflows/`               | one gate per app, scoped to its own folder          |
| `.github/dependabot.yml`           | grouped dependency updates, per ecosystem           |
| `.gitignore`, `.editorconfig`      | ignore and editor rules shared by every app         |

And the layout of the product. The backend and the web client exist; the mobile
client arrives with its own `AGENTS.md` and a row above, on the day it is
built:

| Path          | What                      | Stack              |
| ------------- | ------------------------- | ------------------ |
| `apps/server` | backend REST API          | Django + DRF       |
| `apps/web`    | web UI, mobile-first      | React + TypeScript |
| `apps/mobile` | Android app, built second | React Native       |

The names are deliberate: `server` is the one thing that serves, `web` and
`mobile` are its clients — a folder called `frontend` would describe both and so
distinguish neither. One repository holds all of them, for the reasons in
`docs/decisions.md`.

**Do not create a folder, a config file, or a placeholder for something that does
not exist yet.** Each arrives with the first thing that needs it, and an empty
scaffold is a claim about the project that nobody has made.

## Adding to this repo

- **A new app under `apps/`** brings its own `AGENTS.md` (commands, stack, layout,
  conventions, how its tests run) and a `CLAUDE.md` importing it, plus a row in the
  table above and in `README.md`. **It also means editing every sentence that
  says what exists** — the opening of this file, the status line in `README.md`,
  the status of `docs/domain-model.md`. Those are the ones that get missed,
  because nothing breaks when they go stale and they read as fact anyway.
  Language-level naming — Python and Django,
  TypeScript and React — belongs in that file, next to the code it governs, not
  here. **Its stack is already decided**: read `docs/decisions.md` before
  scaffolding one — D45 for `apps/server`, D46 for `apps/web`, D34 for
  `apps/mobile` — and write the commands and pinned versions into the new
  `AGENTS.md`, leaving the reasoning where it is.
- **A decision with a trade-off** gets an entry in `docs/decisions.md`, in the
  same change that acts on it.
- **Anything else** — CI, a PR template, agent permissions, a dependency policy,
  ignore rules for a language — when the need is real and not before.

## Working on a change

The order matters, and the last steps are the ones that get skipped:

1. **Understand the problem before solving it.** Read the code that already does
   something similar, look for the constraint that is not in the request, and say
   what you found. A request that turns out to be two requests is worth splitting
   here, not halfway through.
2. **Design the work, present it, and wait for approval.** Say what the approach
   is, what you are deliberately not doing and which tests you will write. Where
   two approaches are both defensible, name the trade-off instead of picking one
   silently. Nothing is implemented until the developer approves the plan (D58).
3. **Implement it**, following § Code standards — the closest existing pattern
   first.
4. **Review your own work as if someone else had written it.** Re-read the diff
   before going near the tests: this is where an obvious mistake is still cheap.
5. **Design the tests before writing them.** The success cases, the error cases and
   the boundaries: empty input, a value at the limit, a user who is not allowed,
   the thing that happens twice. A suite that proves only the happy path proves
   very little.
6. **Write the tests, then review those too.** For each one, ask whether it
   actually fails when the behavior it names breaks. A test that passes against
   broken code is worse than no test, because it is trusted.
7. **Run the whole suite, not just the new tests.** Catching regressions is the
   point of having one.
8. **If anything fails — a test, a lint, a regression — go back to the step that
   was wrong and repeat from there.** The work is not done while the suite is red,
   and a test bent until it passes is not a test.
9. **Commit, open the pull request and merge it** (§ Git, § Rules for agents),
   then report what changed, how it was verified, and anything noticed along the
   way and left out.

Steps 1 and 2 scale with the change: a one-line fix does not need a long plan,
but it does need the reason it is the right line — and it still waits for
approval. A change that grows beyond its plan while it is being made goes back to
step 2.

## Code standards

- **Readable and maintainable over optimized.** Prefer the straightforward,
  well-named version. Optimize when there is a measured need, and when you do,
  leave a short comment saying what was measured and why the clear version was not
  enough — otherwise the next reader has to rediscover it, and usually rewrites it.
- **Use the boring, established option.** Standards, patterns, tooling,
  configuration, deployment: pick what the ecosystem already agrees on and what
  the framework does idiomatically, over something clever or bespoke. This applies
  to how things are configured and operated, not only to code. Where this project
  deliberately departs from a common practice, the reason is in
  `docs/decisions.md` — check there before assuming a departure is an oversight.
- **Solve similar problems the same way.** Before adding a model, an endpoint, a
  component, a test, find the closest existing example and mirror its structure,
  naming and layering; reuse the function or the helper that exists instead of
  writing a second one beside it. Three approaches to the same problem cost more
  than the worst of the three, because now every reader has to learn all three.
  Consistency outweighs personal preference — including yours.
- **Comment so that the code can be read, and no more than that.** A comment
  earns its place when it says what the code cannot: why this approach and not the
  obvious one, a constraint coming from outside the file, a trap someone already
  fell into, the shape of a piece of data that isn't self-evident. Public functions
  and non-obvious flows get a short docstring. Skip the comments that restate the
  line — they go stale and then they actively mislead. And when a comment is needed
  to explain *what* is happening, check first whether a better name removes the
  need for it.
- **Effort is not an argument.** How long something takes, or how much code it
  needs, is never a reason to prefer the weaker of two solutions. This project has
  no deadline and no budget, and it is meant to be the best version of itself. When
  two approaches differ in quality, choose the better one and state plainly what it
  requires. Catch yourself when you write "the simpler one is nearly as good", and
  check whether that is a real trade-off or a description of less work.
  This does not license building things nobody needs: code that exists ahead of its
  need is a liability, not diligence, and § Adding to this repo still holds. The
  distinction is between *doing the job properly* and *doing a job that has no
  reason to exist yet*.
- **Design for what is known today; don't freeze for what is not.** Everything
  currently foreseeable belongs in the design, so that the same work is not done
  twice with patches layered on top. But an unforeseeable future is not a reason to
  hedge every decision: build on today's facts, name the condition that would
  overturn a choice, and accept that if the ground moves the answer may be a
  rework — which is a legitimate outcome, not a failure.
- **Prefer the long-term-support line, and the widely used option.** Where a
  project publishes an LTS or stable release line, that is the one this project
  runs: security fixes without a forced feature migration, which matters most on
  something worked on in bursts with weeks in between. The same instinct applies
  to choosing a dependency at all — something with many users has had its bugs
  found by other people, its security issues reported and fixed, and its
  questions already answered somewhere.
- **Adopting a dependency is a decision, not a detail.** Before adding one, look
  at whether it is actively maintained, how many people depend on it, whether it
  rests on a single maintainer, how large a transitive tree it drags in, and
  whether its licence can be combined with this project's. Every dependency is
  code this project ships and an avenue into it (§ Security). A well-established
  library for a hard problem is a good trade; a package that saves ten lines is
  not.
- **Don't add a dependency for something the stack already does.**

### When a better standard turns up

Practices move, and this project will outlive some of its own conventions. If you
come across a pattern, a standard or an approach that is genuinely better than the
one in use — for new code, or for code already written:

1. **Say so, and don't silently apply it.** A new approach introduced quietly in
   one place is the third way of doing the same thing (see above).
2. Once it is agreed, **write it into the relevant `AGENTS.md`** so that it becomes
   the standard for everything new, in the same change that first uses it.
3. **Add a `docs/backlog.md` entry for the code that still does it the old way**,
   with what the new approach is and where the old one is still in place. That
   entry is what keeps a migration from stalling half-done, which is the state that
   costs more than either convention alone.
4. If the change reverses something in `docs/decisions.md`, add a new entry there
   that supersedes it, rather than editing the old one.

## Security

Security is a priority in the design, not a pass at the end. It applies to what
gets built as much as to how it is written.

- **Threat-model before building** anything that touches authentication, another
  person's data, file uploads or an external integration: who can reach it, what
  they can reach that is not theirs, and what happens when input is hostile. The
  product holds several people's private training data in one instance — the
  question "can person A read person B's rows?" has to have an answer in the
  design, not in a later fix.
- **Authorization on every endpoint**, checked against the requesting user, never
  inferred from the client having asked nicely. A missing check on one endpoint is
  the whole boundary.
- **Validate and sanitize at the boundary.** Query through the ORM or with
  parameterized queries, never string-built SQL.
- **Secrets live in the environment**, never in the repository, in a commit, in a
  test, in a log line or in an error message. If one is ever committed, it is
  compromised: rotate it, don't just remove the line.
- **Do not log personal data.** Identifiers, not content.
- **Sample data is invented, never real.** A handle, a name, an address, a body
  weight, a workout — anything written into a test, a fixture, an example, a
  document or a commit message is made up. Not the developer's own details, not
  a friend's, not a real email address. This repository is public, and a detail
  put somewhere to make an example feel concrete is a detail published on
  purpose; the person who wrote it is rarely the one who notices later. Use
  `example.com` and its siblings for addresses, which is what RFC 2606 reserved
  them for.
- **Keep dependencies current**, and treat an advisory as work, not noise.
- **An enabled code path with no consumer is attack surface without benefit.** An
  authentication route, an endpoint or a permission that nothing uses yet is still
  reachable, and nobody is watching it. Build it when the thing that uses it
  exists — designed so that adding it is additive rather than a rewrite.
- Pick the safe default when unsure, and say what you were unsure about.

## Tests

**A change is not done until it is covered.** Whenever a feature is added or
changed, the tests that prove the new behavior come with it, in the same change.

- Check the coverage that exists rather than assuming it: a function with two
  tests about its error handling and none about its result is a gap, not coverage.
- Test the behavior, not the implementation: a test that has to change every time
  the code is refactored is testing the wrong thing.
- Where a test genuinely does not make sense or is not possible — a thin wrapper, a
  third-party integration that cannot be exercised — **say so explicitly and why**,
  in the PR body. That is a decision, and it is fine; what is not fine is silence
  that reads as coverage.
- Each app's `AGENTS.md` documents its runner and the exact commands, and new tests
  match the structure and naming of the ones already there.

## Naming conventions

**The context supplies the namespace.** Inside the repository the path already
says which product this is, so names are generic: `apps/server`, never
`apps/overload-server`, which stutters. A name that *leaves* the repository and
lands in a shared namespace takes the `overload` prefix, because there it has to
be unique.

| Where                                | Convention                                                                       | Example                                         |
| ------------------------------------ | -------------------------------------------------------------------------------- | ----------------------------------------------- |
| Repository, directories, paths       | lowercase `kebab-case`                                                           | `overload`, `apps/web`, `docs/`                 |
| App folders                          | generic, no product prefix                                                       | `server`, `web`, `mobile`                       |
| Names outside the repo               | `overload`-prefixed                                                              | image `overload-server`, database `overload`    |
| Python import package of the backend | `overload`                                                                       | `overload.settings`                             |
| Root metadata files                  | UPPERCASE                                                                        | `README.md`, `LICENSE`, `AGENTS.md`             |
| Documents                            | `kebab-case.md`                                                                  | `docs/backlog.md`                               |
| Environment variables                | `UPPER_SNAKE_CASE`; standard names stay standard, product-specific ones prefixed | `DATABASE_URL`, `OVERLOAD_DEFAULT_REST_SECONDS` |
| Branches                             | `<category>/<issue>-<slug>`, see § Git                                           | `feature/42-rir-tracking`                       |
| GitHub labels                        | `<group>: <value>`, lowercase                                                    | `type: bug`, `area: server`                     |

The label groups are `type:`, matching the branch categories, and `area:`,
matching the folder a change belongs to. GitHub's own `good first issue` and
`help wanted` keep their names, because the platform treats those two specially
and renaming them loses that behavior.

`Overload` with a capital O belongs to prose only — README headings, UI copy, the
GitHub description. It is never part of an identifier, a path, or a filename.

## The API contract

One backend serves every client: the web UI first, the mobile apps later. That
makes the REST API a published contract rather than an internal detail, from the
first endpoint.

- **`snake_case` on the wire.** JSON keys match the Python field names and the
  database columns — one name per concept, from the database through to the
  client. Clients consume the keys as they are and do not camelize them.
- **Paths are `kebab-case`, plural, and versioned:** `/api/v1/workout-sessions/`.
- **One level of nesting, and only where the child cannot exist without the
  parent.** A set lives at `/session-exercises/{id}/sets/{set_number}/`, because a
  set number identifies nothing on its own. The session is not in that path: the
  session exercise already identifies it, and repeating it would force a client to
  carry two identifiers to reach one resource.
- **Writes are idempotent, and addressed by natural key.** A write is a `PUT` to
  the address of the resource, never a `POST` to a collection: a client whose
  connection dropped cannot tell a request that never arrived from one whose
  response was lost, so it retries, and only an idempotent write survives that
  without duplicating data.
- **Authentication is not a resource, and does not follow that rule.** Signing
  in and out are a `POST` to `/auth/sign-in/` and `/auth/sign-out/`. The reason
  the rule above exists — a retried write duplicating a row — has nothing to
  duplicate here, and forcing a session into the shape of a resource would buy
  nothing and cost every reader a moment of doubt.
- **What is edited online only is created with a `POST` to its collection**
  (D65), and the server chooses its identifier. The exercise catalog, programs
  and timers have no queue behind them (D21), so the retry the rule guards
  against never happens to them. Changing one is still a `PUT` to its address,
  with the precondition below.
- **A write carries the version of the row it believes it is updating**, as an
  `If-Match` header holding the `ETag` the client last read. The server answers
  `412 Precondition Failed` if the resource changed in the meantime, rather than
  overwriting the newer value, and `428 Precondition Required` if the header is
  missing — the check is part of the contract, not something a client opts into.
- **Reads are conditional.** The same `ETag` answers `If-None-Match` with
  `304 Not Modified`, which is what makes reopening the app on a bad connection cost
  a header exchange instead of the whole session payload.
- **Errors carry a stable machine-readable code**, in one shape for every
  endpoint: a `code` the client translates, a `detail` in English for logs and for
  whoever is debugging, and a `fields` map of per-field codes for a validation
  failure. A code is part of the contract exactly like a field name — renaming one
  leaves an older client showing nothing.
- **Lists are paginated by cursor**, not by page number: the log grows while it is
  being read, and an offset makes a row appear twice or disappear when something is
  written during the scroll. The price is having no total count, which a history
  does not need.
- **Filters are an explicit allowlist of fields.** Never arbitrary ORM lookups from
  the outside: a `?note__icontains=` nobody designed is a way to read what a
  permission failed to protect, and a free `?order_by=` is a way to make the
  database do unplanned work.
- **A session's date is a date, not a timestamp.** "Monday's workout" has no hour
  and must have no timezone, or a session logged at 23:30 shows up on Sunday for
  someone whose clock is set elsewhere. Every other timestamp is UTC and the client
  formats it.
- A breaking change to an endpoint is a breaking change to every client, including
  the mobile app someone has not updated in three months. Add a field or a
  version; never repurpose an existing one.

## Localization

**The clients ship in Italian and English from the first screen**, and the list
grows from there. This is a product requirement, not a later refinement:
retrofitting i18n means touching every component written without it.

- **No user-facing string is hardcoded.** Every one of them goes through the
  translation layer, from the first component onwards.
- **Source strings are written in English**, like the rest of the repository, with
  Italian as a translation catalog. A key is never a sentence in Italian.
- Dates, numbers, weights and durations are formatted through the locale, not
  assembled by hand. A training log is full of them.
- What the API returns is data, not copy: it sends identifiers and values, and the
  client decides the words. Error responses carry a stable machine-readable code
  the client can translate — not a sentence for the user.
- **Mail is the exception, and the only one.** There is nothing on the other end
  to translate a message, so the server renders it from a template per language,
  chosen by the `locale` on the recipient's profile (D57). That is why `locale` is
  a field and not a browser header.
- The exact library, the catalog layout and the key naming go in the client's own
  `AGENTS.md`, when that client exists.

## Git

The default branch is `master`. Work is tracked in GitHub Issues.

1. Branch from `master`: `<category>/<issue-number>-<short-slug>`, where category
   is `bug`, `feature`, or `improvement` — e.g. `feature/42-rir-tracking`.
2. Open a PR whose title is the sentence describing the change, with
   `Closes #<issue>` in the body.
3. Self-review, then **squash & merge** once both gates are green on a branch up
   to date with `master`, and delete the branch.

An issue is assigned to whoever will do it; a pull request is not, since it already
has an author. The assignee is not there to say who is responsible — with one
developer that is never in doubt — but because the "assigned to you" views are how
work is found again from outside the repository.

Squashing means the history on `master` is one commit per issue, and the PR title
is the message that survives — so write it as a sentence describing the change,
not as a summary of the diff. It does not carry the issue number: GitHub appends
the pull request's own number to the squashed subject, and a title that also
opened with the issue number left two numbers in the log for a reader to
disentangle. The issue is reached through `Closes` in the body, which links the
two in both directions. The commits inside the branch are not wasted work
for being squashed away: they are what makes the change reviewable and what lets a
mistake be dropped before the merge, and § Rules for agents says how to write
them. If a branch ever contains two changes that both deserve to be found later,
that is a sign it should have been two PRs.

## Rules for agents

- **Keep this file current yourself.** When the developer states a new rule, a
  convention or a preference in conversation, write it into the right `AGENTS.md`
  in the same session, unprompted — this file for anything spanning apps, the
  app-level one otherwise. A rule that stays in a chat window is gone when the
  session ends. When a rule *changes*, edit the one that is there instead of adding
  a second one that contradicts it, and if it reverses a decision, record that in
  `docs/decisions.md`.
- **Ask instead of inventing.** This repository is mostly decisions, and a
  plausible guess written into a file becomes a decision nobody took. Where
  something is undecided, say so; if it is blocking, ask.
- **Keep the backlog, without being asked.** The moment something is parked —
  "later", "ignore it for now", a finding the conversation moved past — write it
  into the backlog before moving on, not into a chat message that ends with the
  session. `docs/backlog.md` for anything about the project; `docs/backlog.local.md`
  for anything that disappears on another machine or account. Each entry carries
  the evidence that found it, and is deleted when the problem is gone. Never put a
  secret's value in the committed file.
- **Report what you notice, don't quietly fix it.** While working you will walk
  past things the task did not ask about: a pre-existing bug — including in code
  this change does not touch — an inefficiency worth optimizing, a stale comment, a
  duplicated pattern, a missing test, anything that would be better done another
  way. Say so when you find it, and neither fix it silently nor drop it:
  - **What to report:** where it is, what is wrong, what it costs in practice, and
    what fixing it would take. Enough for the developer to judge it without
    reproducing your reasoning.
  - **Then it is their call**, not yours: fix it now while the context is loaded,
    turn it into its own issue, or park it. Fixing it unasked buries an unrelated
    change in this diff, which is how a one-line fix becomes unreviewable; staying
    silent loses the finding, because you are the only one who was looking there.
  - **If the answer is "later" — or if the conversation simply moves past it —
    write it into the backlog before moving on**, with the evidence that found it.
    See *Keep the backlog* above. This is the step that actually gets skipped: a
    finding raised in a chat message and not written down is gone with the session.
  - For a better pattern or standard rather than a defect, the steps are in
    § When a better standard turns up.
- **Write down what you learn.** A constraint, a command that must be run a
  certain way, a trap that cost time: add it to the relevant `AGENTS.md` as part
  of the same task. Record the confusing symptom too, not just the fix.
- **Commit your own work, and carry an approved change through to `master`.**
  Commit the change once it is done, without waiting to be asked. Once the
  developer has approved the plan (§ Working on a change), the agent pushes the
  branch, opens the pull request, closes the pull requests the approved work makes
  redundant, and squash-merges into `master` itself (D58) — on these conditions:
  - **Nothing is left uncovered.** Every behavior the change adds or alters is
    covered by tests the agent wrote or updated (§ Tests), and the whole suite
    and every check are green, locally and in CI. A missing check counts as a red
    one.
  - **The diff matches the plan.** Re-read the final diff against the approved
    plan before merging. Work that grew beyond it goes back to the developer
    instead of being merged.
  - **Through the ruleset, never around it.** `master` is never pushed directly;
    no administrator bypass, no change to the ruleset, no disabled or skipped
    check.
  - **`master` is checked after the merge.** If the merge turned its CI red,
    revert it at once, without asking — the revert restores what was approved —
    and present the fix as new work.

  Deploying stays the developer's (D36), and so does anything outside an
  approved plan. Do not add yourself as a co-author.
- **Commits have to be worth reading.** The history is how a change gets
  understood, found and reverted a year from now, so:
  - **One concern per commit.** A fix travels with the tests that prove it;
    tooling, documentation and an unrelated fix each get their own. A commit that
    can only be described with "and" is two commits.
  - **A subject that says what changed and, when it is not obvious, why** —
    imperative, no trailing full stop. "Fix RIR validation rejecting zero", not
    "fixes" or "update models.py". Use the body for the reasoning that will not
    fit.
  - **Never a commit that does not work.** No broken intermediate state that a
    later commit repairs.
  - Commit on the branch for the work. Nothing goes straight onto `master`: the
    ruleset on the repository refuses a direct push from anyone, including the
    owner, and that is deliberate.
- **Prose wraps at about 80 columns.** Markdown here — this file, the documents,
  a PR body — is written to wrap so that a diff shows the sentence that changed
  instead of a whole reflowed paragraph. Don't count characters, and don't reflow
  a file you are not otherwise editing. Tables are exempt.
- **The repository is in English, the conversation is in Italian.** Everything
  that lands in the repository is written in English, without exception: file and
  directory names, identifiers, comments, docstrings, commit messages, issue and PR
  titles and bodies, documents, this file, and both backlogs. The conversation with
  the developer is in Italian. The one thing that is neither is copy shown to a
  user, which goes through the translation layer — see § Localization.

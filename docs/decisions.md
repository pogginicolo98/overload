# Decisions

Why this project is set up the way it is. One entry per decision that has a
trade-off someone will question later — not a log of every choice.

- **Append-only.** An entry is not rewritten. When a decision changes, add a new
  entry that supersedes it and leave a line on the old one pointing forward: the
  record of a decision that was later reversed is worth more than a tidy file.
- Entries are numbered `D<n>` and referred to by number.
- Conventions that follow from a decision live in `AGENTS.md`, so that they are
  read where they apply. This file holds the reasoning.

---

## D1 — One repository for backend, web and mobile

*2026-08-27*

**Decision.** A single repository, `overload`, holding the Django backend, the
React web UI, and later the mobile apps, under `apps/`.

**Why.** Every client consumes the same REST API, so an endpoint change and its
consumers belong in one commit; split across repositories the same edit becomes
two coordinated pull requests and a version bump. The web UI will generate its
types from the backend's OpenAPI spec, and spec and consumer in one repository
cannot drift apart unnoticed. There is one developer, so the reason polyrepo
exists — independent teams on independent release cycles — does not apply, and
will not apply when the users are a handful of friends. An AI agent also works
better with the whole system in view, since most tasks here cross the API
boundary.

**Consequences.** CI, when it exists, must be scoped per app so that a change to
one does not run everything. The repository will hold several toolchains, each
with its own lock file and its own `AGENTS.md`.

**Escape hatch.** `git subtree split` extracts a component with its history
intact if it ever needs its own repository. Merging two repositories that grew
apart is the expensive direction, which is why starting joined is the reversible
choice.

## D2 — `server`, `web`, `mobile`: generic inside, prefixed outside

*2026-08-27*

**Decision.** Folders under `apps/` carry no product prefix — `apps/server`, not
`apps/overload-server`. Names that leave the repository do carry it: the Docker
image is `overload-server`, the database is `overload`. The backend is `server`
and the browser client is `web`.

**Why.** Inside the repository the path already says which product this is, so a
prefix only stutters, the way `overload.overload_utils` would. Outside, the name
lands in a shared namespace and has to be unique. `server` rather than `api`
because that component will also carry the Django admin and, if one appears, a
worker. `web` rather than `frontend` because `mobile` is a frontend too: a name
that describes both distinguishes neither.

**Consequences.** Two naming rules instead of one, and the boundary between them
has to be stated — it is, in `AGENTS.md` § Naming conventions.

## D3 — `snake_case` JSON on the wire

*2026-08-27*

**Decision.** JSON keys are `snake_case`, matching the Django field names and the
database columns. Clients consume them as they arrive; the generated TypeScript
types carry `snake_case` properties. The usual alternative — camelizing the API,
one line of DRF configuration — is rejected.

**Why.** One name per concept, from the database column through the serializer,
the OpenAPI spec, the generated type and the React component: grepping
`target_rir` finds every place it appears in the system. A field name in a
backend log, in a validation error and in the browser's Network tab is the same
string, which is exactly what makes a serializer error cheap to trace. And there
is no transformation layer to debug, nor a key that camelizes ambiguously
(`rir_1` → `rir1`? `rir_1`?).

**Consequences.** The cost is paid in the client: `session.target_rir` inside
otherwise `camelCase` TypeScript. The rule that keeps this coherent rather than
sloppy is that the API type *is* the boundary — data crossing it keeps the
server's spelling, and anything the UI invents for itself is `camelCase`.
Reversing this once mobile clients are in the field would break every client at
once, so it would need a new API version.

## D4 — MIT license

*2026-08-27*

> **Superseded by D43.** The licence is AGPL-3.0-or-later. The consequence noted
> below — that MIT lets someone host a closed fork — is exactly what was reconsidered.

**Decision.** MIT, with the repository private for now and public later.

**Why.** The intent is that the project can be read, reused and forked freely
once it is worth publishing. MIT is the shortest license that says so, and the
one contributors need no explanation for.

**Consequences.** Someone can host a closed fork of Overload without publishing
their changes. AGPL-3.0 is the license that prevents exactly that for a hosted
service; it was not chosen because discouraging reuse costs more here than a
hypothetical closed fork. Relicensing later is possible while the author is the
only copyright holder, and gets harder with each outside contribution.

## D5 — `master`, and an issue-driven workflow

*2026-08-27*

> **Amended by D44** on one point: a pull request title no longer carries the issue
> number. Everything else below stands.

**Decision.** The default branch stays `master` as GitHub created it. Work is
tracked in GitHub Issues; branches are `<category>/<issue>-<slug>` with category
`bug`, `feature` or `improvement`; PRs are titled `#<issue> <issue title>` and
squash-merged. Conventional Commits were considered and not adopted.

**Why.** Anchoring every branch and PR to an issue puts the context in the issue,
where it can hold screenshots and a conversation, instead of compressing it into a
commit subject. With squash & merge the PR title becomes the commit message, so
the history stays readable without a second convention on top. Conventional
Commits earn their keep when a CHANGELOG and version bumps are generated from the
history; there are no releases yet, and the rule can be layered on later without
rewriting anything.

**Consequences.** No machine-readable history, so a CHANGELOG is written by hand
if one is ever needed. `master` rather than `main` diverges from the current
default of most tooling; nothing here depends on the name, and renaming it costs
more once branches and CI exist than it saves.

## D6 — Nothing is scaffolded before it is needed

*2026-08-27*

**Decision.** The repository contains only what is in use today. No empty
directories, no CI for apps that do not exist, no configuration files kept "for
later". This replaced a first attempt that imported a full project scaffold —
`AGENTS.md` files for three apps, CI workflows, a PR template, agent permissions —
from a starter kit built for a different project.

**Why.** A scaffold carried over from elsewhere describes that project, not this
one: it arrived with commands nobody runs, dependency policies for tools nobody
installed, and backlog chapters about infrastructure nobody has. An agent reads
those files as fact and acts on them, which makes a plausible-looking scaffold
more expensive than an empty repository. The same holds for a placeholder written
here: an `AGENTS.md` describing an app that does not exist is a claim nobody has
made.

**Consequences.** Each new part of the project has to bring its own setup — its
`AGENTS.md`, its ignore rules, its CI step — at the moment it is created, rather
than finding them ready. That is the intended trade: setup written when its shape
is known instead of guessed.

## D7 — Italian and English in the clients, from the first screen

*2026-08-27*

**Decision.** The web UI and the mobile apps support Italian and English from the
start, with every user-facing string going through a translation layer and English
as the source language. The repository itself stays entirely in English, both
backlogs included; the conversation between the developer and an agent is in
Italian.

**Why.** The users are Italian, and the project is meant to be published as open
source, so it needs to be readable and contributable by people who are not. Doing
this from the first screen costs a translation function around each string;
retrofitting it costs a pass over every component ever written, and in practice it
never fully happens — the strings that are missed are the ones nobody looks at.
English as the source language keeps the repository consistent with itself, and
makes the code readable by anyone who might contribute.

**Consequences.** Two catalogs to keep in sync from day one, and a small tax on
writing any UI. Dates, numbers, weights and durations have to be formatted through
the locale rather than assembled, which a training log makes unavoidable anyway.
The API stays out of it: it returns data and machine-readable error codes, never
sentences meant for a user — which is also what keeps a mobile client from
depending on the wording of a server message.

## D8 — No dependency on Google Play services

*2026-08-27*

**Decision.** No part of Overload depends on Google Play services, on any Google
SDK, or on device attestation. This binds the future Android app, and it is a
constraint on library choice rather than a preference.

**Why.** The primary user's phone runs GrapheneOS with sandboxed Play services and
no Google account signed in. Apps that call the Play Integrity API fail there,
because that API asks whether the OS is *certified by Google* rather than whether
the device is intact — the native, hardware-backed Key Attestation answers the
stronger question without Google in the path. Overload has no reason to ask either
question: an account is protected by authentication, not by the client's operating
system. A Play services dependency would exclude the person the product is built
for, and would be adopted by accident — through a library, not a decision.

**Consequences.**

- **Notifications:** the rest timer uses *local* notifications and a foreground
  service, which are platform APIs. If server-initiated push is ever needed,
  UnifiedPush (self-hostable, e.g. ntfy) rather than FCM. Firebase, in any of its
  products, is out — including Crashlytics, for which Sentry is the replacement.
- **Sign-in:** no Google Sign-In. Invitation plus password, which the decision on
  how users are created already settles.
- **Distribution:** the Play Store is not a channel for this application.
  *(Superseded in part by D9: distribution goes through a self-hosted F-Droid
  repository rather than Obtainium.)*
  *(Correction, 2026-08-27: this bullet originally said the Play Store cannot
  install anything on a device with no Google account, which is wrong. The phone
  has both the Play Store and Play services sandboxed and installs Play
  applications anonymously through Aurora Store; what fails there is only the
  device-integrity check. The conclusion is unaffected for a different reason: a
  self-signed build of ours is not on Play, so no Play client can fetch it.)*
- **Library review becomes part of choosing one:** for every mobile dependency,
  check what it transitively requires from Google Play before adopting it. The
  usual carriers are the map wrappers, the Firebase modules and anything doing
  Google Sign-In.
- The web client is unaffected: a PWA has no Play services dependency at all. Web
  Push, if used, goes through Google's infrastructure on Chrome but through
  Mozilla's on Firefox.

## D9 — The Android app is distributed through a self-hosted F-Droid repository

*2026-08-27*

Supersedes the distribution consequence of D8.

**Decision.** The Android app is published to an F-Droid repository we host
ourselves — a static directory of APKs plus a signed index, generated with
`fdroidserver` and served over HTTPS from the same host as the application, under
`/fdroid/`. It is added to the F-Droid client by a URL carrying the repository
certificate fingerprint.

**Why.** F-Droid is already installed on the primary user's phone, so the app
arrives in a store they already use, with an icon, a description, a changelog and
ordinary update notifications, instead of requiring a second tool alongside it.
Obtainium, the earlier answer, needs no index to maintain but is one more app to
install for a single purpose. Aurora Store, also in use on that device, is a Google
Play client and can only install what Play carries, so it is not a channel for a
self-signed build. Submitting to the official F-Droid repository is a different
thing entirely — reproducible builds from source and a review process, aimed at a
wide audience — and is not worth it for an app used by a handful of people, at
least while the project is private.

**Consequences.**

- **Two signing keys, with very different failure modes.** The *APK* key is what
  Android checks on every update: losing it means nobody can update, only
  uninstall and reinstall, losing local data. The *repository* key signs the index:
  losing it only forces everyone to re-add the repository under a new fingerprint.
  Both live in CI secrets and in an offline backup; the APK key is the most
  valuable secret in the project, worth more than the server, which is
  reproducible.
- **The fingerprint is part of the repository URL.** Without it a
  man-in-the-middle could substitute the index, so the URL is always distributed
  with it — a QR code being the practical way to hand it to someone else.
- **Releasing becomes a CI job:** build the APK, sign it, regenerate the index,
  publish the directory. The official `fdroidserver` Docker image does the last two
  steps.
- Hosting the index on GitHub Pages was rejected while the repository is private,
  since Pages on private repositories requires a paid plan and would mean a second,
  public repository just for the index. The application host already serves HTTPS.
- The same repository can carry other personal apps later, and a nightly channel
  can coexist with the stable one either as a second repository or through an
  application ID suffix, so both builds can sit on one phone.

## D10 — Accounts exist by invitation only

*2026-08-28*

**Decision.** There is no public registration. An account is created from an
invitation link carrying a token with an expiry; the invited person sets their own
password. Anyone already inside can issue one.

**Why.** The users are the author and a handful of friends, all of them known in
person. Public registration would bring email verification, password recovery,
rate limiting and abuse handling — a meaningful amount of code and operational
surface, built to serve nobody. An invitation link is a token, a check and an
expiry, and the person still sets their own password, so nobody has to hand around
credentials.

**Consequences.**

- No transactional email is needed to *create* accounts: the link travels through
  whatever chat the two people already use. Self-service password reset will need
  one eventually, and sending mail from a small VPS is a losing battle, so it will
  be a transactional provider on a free tier or nothing at all — resolved when the
  need is real, not now.
- The instance stays closed by default, which is also the safest position for a
  service holding several people's private training data.

## D11 — What the first release covers

*2026-08-28*

**Decision.** Version one covers strength training completely — programs,
sessions, sets with load, reps and RIR, the timer, and the charts built on them.
Everything else that appears in the author's weekly log is representable but not
structured: a day can be marked as a run, a sport or rest, with a free title and a
note.

Deliberately out, each with its own reason:

- **Structured running data** (heart rate zones, pace per kilometer, cadence,
  stride). It is about fifteen fields per run, copied by hand from a watch — the
  kind of data entry that is abandoned after three weeks. It belongs to an import
  from the watch, whenever that happens.
- **Body measurements and weigh-ins.** Wanted later, and the model already leaves
  the seam: body weight lives on the profile and is snapshotted onto sessions, so
  weigh-ins can feed it without changing history.
- **Progress photos.** Only a profile avatar, so there is no media pipeline to
  build.

**Why.** The point of the product is that the weekly Markdown file can be closed.
That needs strength training to be complete and the rest of the week to be
*present*, not detailed: a day marked "climbing" with a note is enough to stop the
file from being the only complete record. Structuring what a watch already records
would be doing by hand what should be imported.

## D12 — No per-profile feature flags

*2026-08-28*

**Decision.** There is no system of features enabled or disabled per person.
Personalization comes from two things instead: sections that have no data stay out
of the way, and a profile holding real preferences — units, language, default rest,
whether to show RIR.

**Why.** The original goal was that each person should see the product they use.
Since every object already belongs to someone, that happens on its own: a person
who never creates a timer has no timers. A flag registry would add a model, an
administration screen, branches through the code and a test matrix that doubles,
to reproduce an effect the data already produces — and every new feature would owe
it a flag.

**Consequences.** The distinction to keep in mind is between *configuring* and
*switching on*: preferences configure, and they live on the profile. If a feature
ever genuinely needs to be hidden from some people rather than merely unused by
them, that is the day to revisit this, with a new entry.

## D13 — Historical data is imported by scripts, not by a feature

*2026-08-28*

**Decision.** Importing an existing training history — the author's Markdown
files, a friend's differently shaped CSV — is done with a one-off script per
source format, living under `tools/`, not with an import screen in the product.

**Why.** A configurable importer with format templates and a mapping UI is a large
feature serving perhaps three people, once each. A script can be ugly and specific,
can be rerun until the result is right, and leaves nothing behind in the product.
It also has to be idempotent and re-runnable, because the first run will be wrong.

**Consequences.** `tools/` gets created by the first import script and not before.
A useful side effect: importing the author's history seeds the exercise catalog
with the exercises he actually uses, muscle groups and load modes included, which
is otherwise a tedious first hour in the app.

## D14 — The log works offline

*2026-08-28*

> **Superseded by D21.** The requirement stands — a dropped connection must not
> interrupt logging or lose an entry — but the mechanism below was built for
> concurrent writers that do not exist. Client-generated identifiers, the local
> database, tombstones and the synchronization cursor are all withdrawn. Read D21
> for what replaced them.

**Decision.** Recording a workout does not require a network. Sets are written
locally and synchronized afterwards; the client is the source of truth while a
session is in progress.

**Why.** The data is entered in a gym, between one set and the next, on a phone —
the situation where signal is least reliable and where losing an entry is most
annoying, because the number is gone for good the moment the set is over.
Retrofitting this later means revisiting every screen that writes, which is why it
is decided before the first one is written.

**Consequences.**

- **Identifiers are generated by the client** (UUIDv7 rather than sequential
  integers): a set logged with no network needs an identity before the server has
  ever seen it.
- **Writes are idempotent.** The same operation retried three times across a
  flapping connection must produce one result, so writes are addressed by the
  client's identifier rather than posted to a collection.
- **There is a local outbox** that survives the browser being closed, with retry
  and backoff, and every record carries a modification time.
- **The interface is optimistic by construction**: it writes locally, shows the
  result immediately, and reconciles later. This is a way of writing every form,
  not an error case added to a few of them.
- **No synchronization framework and no CRDT.** A session belongs to one person,
  recorded from one device, while it happens: there is no concurrent editing to
  reconcile. Last-write-wins per record, over a small hand-written outbox, is the
  whole problem. RxDB, ElectricSQL, PowerSync and their kin solve collaborative
  editing, and their weight and lock-in would be paid for a problem this product
  does not have.
- **The synchronization logic is written in plain TypeScript, isolated from the
  components.** It is the part a future native client reuses whole; spread through
  React hooks it would have to be rewritten, and two clients would then diverge in
  their bugs.

## D15 — A PWA first, a native Android app later

*2026-08-28*

**Decision.** The first and only client is an installable progressive web app. A
native Android app comes later, as an improvement rather than a prerequisite.

**Why.** The rest timer was the feature that could have forced a native app
immediately, because a browser tab in the background does not keep reliable time.
It does not, because the phone is in hand or propped up between sets: the timer
holds a Screen Wake Lock and runs in the foreground, which is what the standalone
timer app it replaces effectively does anyway. Everything else the product needs —
offline storage, installation to the home screen, notifications on Android — a PWA
already provides. One client means one implementation of the screens and one of the
synchronization, on a project with one developer.

**Consequences.**

- The timer keeps the screen awake while a session is running, and this is a
  deliberate behavior to state in the interface, not a side effect.
- **This assumption gets tested in the gym, early**, on the primary user's own
  phone. If a timer that only runs in the foreground turns out to be unusable in
  practice, this entry is superseded and the native app moves forward — which is
  precisely why the synchronization logic is kept reusable.
- Distribution of the eventual native app is settled in D9, and D8 keeps it free
  of Google Play services.
- iOS is not addressed. Friends on an iPhone get the web app with its limits until
  a native client exists, and that is the trade accepted for now.

## D16 — PostgreSQL

*2026-08-28*

**Decision.** PostgreSQL is the database, in production, in development and in the
test suite. MySQL, which the author has also used, was considered; SQLite is not
configured as an alternative anywhere.

**Why.** The features that matter here are the ones Postgres has and MySQL either
lacks or does worse: real table-level `CHECK` constraints, so "RIR is between 0 and
5" and "load is not negative" are enforced by the database rather than hoped for in
the application; partial and expression indexes; `JSONB` with indexing for the
handful of shapes not worth normalizing yet, such as the free payload of a
non-strength session; and window functions, which is what "the best set of this
exercise in the last three months" actually is. Django treats it as the first-class
backend.

**Consequences.** Running the tests requires a database rather than a file, which
is the trade for having no class of bug that only production can show —
constraint behavior, transaction semantics, timezone handling. Development and CI
both need a Postgres container, and that is documented wherever the commands are.

## D17 — The runtime stays as small as it can

*2026-08-28*

**Decision.** No orchestrator and no task queue. The server runs as a handful of
containers under Docker Compose: the application, Postgres, and a reverse proxy.
Kubernetes is not used. Celery, which the author has used before, is not added
until there is a job that genuinely needs it.

**Why.** The target is a VPS of around five euros a month with one or two gigabytes
of memory, serving a handful of people. Kubernetes solves problems that begin with
several nodes and several teams; here its control plane would consume more than the
application. Celery with a broker means three more processes and a few hundred
megabytes for work that does not exist yet: nothing in the product currently needs
to happen outside a request.

**Consequences.**

- When background work does appear, the progression is deliberate: a Django
  management command on cron for anything periodic, then a lightweight queue if
  something must happen out of band, and Celery only if the work becomes genuinely
  distributed. Each step is a new entry here.
- Containerizing properly under Compose keeps the portability that an orchestrator
  would also have given: if one is ever needed, the Dockerfiles carry over
  unchanged.

## D18 — Session cookies for the web, per-device tokens for the native client

*2026-08-28*

**Decision.** Each client gets the credential that is safest for it, rather than
one scheme stretched across both.

- **The web client authenticates with a Django session cookie**: `HttpOnly`,
  `Secure`, `SameSite=Lax`, long-lived and refreshed on use, with CSRF protection
  on unsafe methods.
- **The native client will authenticate with an opaque per-device token**, stored
  hashed on the server, held in the platform's secure storage, and sent in an
  `Authorization` header. It is revocable one device at a time.

The backend defines both; a client never invents its own. Authorization is
identical either way and never depends on which credential arrived.

**Why not one scheme for both.** Because either single answer means giving one of
the two clients the weaker option. A cookie is the stronger credential in a
browser and the awkward one in a native app; a token is the natural fit in a native
app and, in a browser, a credential that JavaScript can read.

**Why a cookie in the browser.** `HttpOnly` means script cannot read it, so a
cross-site scripting flaw cannot exfiltrate the credential. This is worth being
precise about, because `HttpOnly` is often oversold: an XSS can still *act* as the
user from the compromised page. What it cannot do is carry the credential away and
keep using it from elsewhere, later. That is the difference between an attacker who
acts during a compromise and one who keeps the keys to the account — and this
instance holds several people's private training data. Django's session machinery
also already exists in the project, since the admin uses it.

**Why a token in the native app.** Cookie jars across app restarts are not uniform
across platforms, CSRF in a native client is an awkward fit, and the platform's own
secure storage — Keystore, Keychain — is designed for exactly this. Per-device
tokens also make "sign this phone out" a single row to delete.

**Token authentication is designed for now and enabled when its client exists.**
Not because of the work involved, which is small, but because an authentication
route with no consumer is reachable surface that nobody is watching (see
`AGENTS.md` § Security). Adding it stays additive by design: authorization logic
never inspects the credential type, the two login endpoints are separate, and CSRF
enforcement belongs to the session authentication class alone.

**Consequences.**

- **The web client and the API share an origin.** The reverse proxy serves the
  application and `/api/` from the same host. This is what keeps cookies simple; if
  the frontend ever moves to a different origin — a CDN, a separate static host —
  cross-site cookie rules and CORS make this decision worth reopening, and a rework
  of authentication is an accepted outcome rather than something to hedge against
  now.
- **The session lifetime is long** — of the order of a year, refreshed on each
  request. The default of two weeks suits a website, not an application opened when
  someone goes to the gym, and D14 rules out any credential that needs a network
  round trip to stay valid.
- The client reads the `csrftoken` cookie and returns it in `X-CSRFToken` on
  writes, including the writes replayed from the offline queue by the service
  worker.

## D19 — The user model

*2026-08-28*

**Decision.** A custom user model built on `AbstractBaseUser` and
`PermissionsMixin`, with a UUIDv7 primary key, `username` as the login and public
handle, and the personal preferences as fields on the same model. Password hashing
is Argon2id. It exists in the first migration.

**Why `AbstractBaseUser` and not `AbstractUser`.** `AbstractUser` brings
`username`, `first_name` and `last_name`. This product needs a single
`display_name` — the name shown on a shared profile, which is not a first and last
name — so the inherited pair would stay as two columns nobody writes, plus a
permanent ambiguity about which field is the real name. Declaring the fields
explicitly costs a manager and two methods, and Django documents it as a supported
path rather than a workaround. `PermissionsMixin` stays, because the admin needs
it.

**Why the preferences live on the user and not in a `Profile`.** The one-to-one
profile is a pattern from before user models could be replaced, and it carries a
failure mode: the profile row can be missing. A user created by the admin, by an
import script or by a test that bypassed the signal makes every `user.profile.x`
raise in production, and the usual fix — a `post_save` signal — hides the problem
instead of removing it. Preferences are one row per person that exists by
definition: `display_name`, avatar, locale, units, default rest, whether to show
RIR, body weight and whether it follows weigh-ins.

**Consequences.**

- **The username is a public identifier**, so it needs the discipline of one:
  ASCII letters, digits, `_`, `.` and `-`, no leading or trailing separator and no
  consecutive dots — Unicode characters that look like Latin letters would let
  someone register a handle that reads like another person's. Uniqueness is
  enforced case-insensitively through a functional constraint on `LOWER(username)`,
  or `Nicolo` and `nicolo` become two accounts with two URLs. A list of reserved
  names is refused: `admin`, `api`, `me`, `login`, `static`, `settings`,
  `overload`.
- Changing a username breaks links already shared. It is allowed, said plainly in
  the interface, and if shared profiles ever circulate widely a redirect from the
  previous handle is the answer.
- **A UUID primary key** rather than a sequential integer: identifiers reach shared
  URLs and API payloads, and a counter tells everyone how many people use the
  instance. UUIDv7 keeps the index ordered by creation time, so the cost against an
  integer key is negligible.
- **Argon2id is first in the hasher list**, with PBKDF2 kept behind it so any
  existing password migrates on next login. Django defaults to PBKDF2 only to avoid
  a dependency; Argon2 resists GPU cracking by construction rather than by
  iteration count, and Django supports it officially through `argon2-cffi`.
- Changing `AUTH_USER_MODEL` after migrations exist is the most painful change
  Django has, which is why every part of this is settled before the first one.

## D20 — Registration and sign-in

*2026-08-28*

**Decision.** Registration starts from an invitation link (D10) and asks for as
little as possible, in three steps of decreasing obligation:

1. **Username, password, confirmation.** After this step the account exists and
   works.
2. **Optional:** display name (defaulting to the username), email, profile
   picture. Entering an email starts a verification before continuing.
3. **Preferences:** body weight — with a note saying what it is for and that other
   people never see it — units, default rest, whether to show RIR.

An email can be added and verified later from the profile. Once verified it can be
used to sign in in place of the username, so the sign-in form asks for
"username or email" and a password.

**Why in this shape.** The account is usable after the first screen, so nothing
mandatory is collected to serve a feature the person may never use. Every field
after that is either something they chose to share or something that configures
their own experience, which is the privacy position the product takes: the default
is to hold as little as possible about someone, and each addition is theirs to
make.

**Consequences.**

- **The verified email and the pending one are two fields.** If a new address
  replaced the confirmed one immediately, a typo during an email change would leave
  the account's only recovery channel pointing at a mailbox that does not exist.
  The confirmed address keeps working until the new one is verified.
- **Sending email is needed from the first release**, not later as D10 assumed,
  because verification sits inside registration. Mailgun on its free tier in
  production, Django's console backend in development. The application degrades
  cleanly when no provider is configured: the email section is unavailable rather
  than raising.
- **Verification tokens** are signed, single-use and time-limited, and compared in
  constant time.
- **Sign-in never reveals whether an identity exists.** The same message and
  comparable response time for an unknown username and for a wrong password. The
  endpoint is rate limited from the first release, not as a later addition.
- **Biometric sign-in is a local lock, not a remote factor.** The server cannot
  verify anything biometric. What happens is that the per-device token from D18 is
  stored in the phone's hardware keystore, marked as usable only after user
  authentication; the fingerprint unlocks local access to it, and the token then
  travels as always. This is why server-side revocation stays essential: losing the
  phone is answered by deleting the token row, not by the fingerprint.
- **Sessions are long and renew as they are used** — of the order of a year, since
  D14's successor still rules out any credential needing a network round trip to
  stay valid.
- **Sensitive operations ask for the password again**, even inside a valid session:
  changing the password or the email, revoking a device, deleting the account. With
  a year-long session on a phone that lives in a gym bag, this is the difference
  between someone finding an unlocked phone and seeing the training log, and
  someone taking over the account.
- Passkeys are the natural evolution and are excluded as the *only* method by D8,
  since Android's system credential provider goes through Play services. They stay
  possible later through an external provider or a hardware key.

## D21 — Network resilience instead of an offline mode

*2026-08-28*

Supersedes D14. Amended by D23 on one point: the identifier of a *session* is
chosen by the client, so that starting a workout can be queued like everything
else.

**Decision.** The client talks to the server normally. When the connection drops,
writes are queued locally and replayed automatically when it comes back, the way a
messaging app sends a message written with no signal. There is no local database, no
synchronization protocol, no client-generated identifiers and no conflict
resolution.

**Why the earlier design was too much.** D14 built for concurrent writers. In
practice one client writes per user: a phone, in a gym, during a session. Nobody
edits the same set from two places at once, so last-write-wins, modification
timestamps from the client, tombstones and an incremental cursor were all machinery
answering a question this product does not ask. What remains of the requirement is
the part that matters — a set entered between two exercises must never be lost
because the signal went.

**Writes are idempotent because they are addressed by natural key.** This is the
one condition that makes the simple version safe, and it is not optional. Consider
a `POST` that reaches the server, creates the row, and whose response is lost on
the way back: the client cannot distinguish "never arrived" from "arrived, answer
lost", so it retries, and a second row appears. Duplicated sets are exactly the
kind of silent wrong data this product exists to avoid.

The data already has natural keys, so no identifier has to be invented:

```
PUT /api/v1/workout-sessions/{id}/exercises/{id}/sets/{set_number}/
```

Sent twice, this produces one row: the second call is an update with identical
values. A session is keyed by user, date, program day and an ordinal, so creating
one is a `PUT` as well. `DELETE` is idempotent by construction — a 404 on the
second attempt is treated as success. The client's queue is then just a list of
requests to replay in order, with no mapping between temporary and real
identifiers.

**Stale writes are refused, from the first release.** A phone can leave the gym
with a queued write while the same set is edited from a browser; when the phone
reconnects, its version would overwrite the newer one. So every write carries the
version of the row the client believed it was updating, and the server refuses it if
that changed in the meantime, asking rather than guessing. This is included now
rather than later because it is the shape of every write request, and changing that
once a mobile client is in the field is a change to a published contract.

**What is deliberately given up, and said out loud.**

- **A cold start with no network shows nothing.** The resilience covers a
  connection that drops while the app is in use, not disconnected use.
- Which is why **opening a session prefetches** what is needed between sets: the
  day's plan and the previous performance of each exercise. If there was no network
  then either, those references are simply absent.
- **Programs, timers and history are edited online only.** They are things done on
  a sofa, not between two sets, and they get no queue.

**Consequences.** The base model keeps a UUIDv7 primary key generated by the
server, `created_at` and `updated_at` from the server clock, and a version for the
check above. Soft deletion and its partial unique indexes are gone with the
tombstones, and so is the whole class of bug where a record deleted on one device
reappears from another.

## D22 — Invariants live in the database

*2026-08-28*

**Decision.** Every invariant that can be expressed in SQL is a database
constraint, written in the same migration as the model it protects — not validated
only in a serializer. Application-level validation stays as the layer that produces
a good error message, not as the only thing standing between the data and a bug.

**Why.** Half the reason D16 chose PostgreSQL. A serializer protects the path
through the API; a constraint protects the data against every path, including a
management command, an import script, a fix applied by hand in a shell at eleven at
night, and a bug in the serializer itself. The product exists to be able to look
back at what was done, so a wrong number stored silently is its worst possible
failure.

**What that means concretely.**

| Where             | Constraint                                                                        |
| ----------------- | --------------------------------------------------------------------------------- |
| `PerformedSet`    | reps not negative, RIR between 0 and 10, load not negative, set number at least 1 |
| `PerformedSet`    | one row per session exercise and set number                                       |
| `ProgramBlock`    | at least one target set                                                           |
| `ProgramExercise` | target reps at least 1, and the maximum not below the minimum                     |
| `TimerStep`       | repeat count at least 1, duration and reps consistent with the step kind          |
| `Exercise`        | load mode among its allowed values, unique on the lowercased name                 |
| `User`            | unique on the lowercased username and on the lowercased email                     |
| `Invitation`      | token unique, expiry after creation                                               |
| everywhere        | the value of every set of choices constrained in the database too                 |

**Three things worth more than the list.**

- **Loads are `Decimal`, never `Float`.** Real loads in the log are 31.3, 52.3,
  6.25: in binary floating point 31.3 is not 31.3, and volume totals accumulate the
  error. Six digits with two decimals reaches 9999.99 kg and is exact.
- **RIR is allowed 0 to 10, not the canonical 0 to 5.** A constraint that is too
  tight does not protect data, it rejects legitimate data — and it does so in a gym,
  mid-set, which is the worst possible moment for an incomprehensible error. Wide
  enough to be generous, narrow enough to catch garbage.
- **Ordering constraints are deferrable.** `(parent, order)` unique is right, but
  swapping two items violates uniqueness *during* the transaction even though the
  final state is valid, which otherwise forces tricks like passing through a
  negative index. PostgreSQL can defer a constraint to commit time, and Django
  expresses it directly.

**And what a constraint cannot do, stated rather than pretended.** "A timer nests
one level deep" requires following a foreign key, which a `CHECK` cannot. That one
is enforced in the model's validation and in the serializer, and the limitation is
written here so nobody assumes the database is holding it.

**Consequences.** Because the test suite runs on PostgreSQL (D16), these
constraints are exercised rather than skipped — and each one gets a test that shows
it rejects what it claims to reject. A constraint with no test is a claim.

## D23 — How a write is addressed

*2026-08-28*

Amends D21, which said no identifier is ever generated by the client.

**Decision.** A write is a `PUT` to the address of the resource, and that address
is its natural key:

```
PUT /api/v1/session-exercises/{id}/sets/{set_number}/
PUT /api/v1/workout-sessions/{uuid}/
```

**The identifier of a session is chosen by the client** — a UUIDv7 generated on the
device. Every other identifier comes from the server.

**Why this one exception.** D21 left a hole exactly at the gesture that opens a
workout. Everything after "start DAY 1" could be queued and replayed, but creating
the session could not, because its identifier had to come from a server the phone
might not be able to reach — in a basement gym with no signal at the door, the app
would refuse to start the very thing it exists for. Addressing a session by date
instead was considered and rejected: sessions get moved between days constantly, so
the date cannot be part of an identity, or moving one would mean deleting a
resource and creating another, breaking any write still queued against it.

The exception brings back none of what D21 withdrew. There is still no local
database, no synchronization cursor, no modification timestamp from the client and
nothing to reconcile: one client writes per user, and a repeated `PUT` to a chosen
address is the same row.

**Consequences.**

- A client that invents an identifier must use UUIDv7, not v4, so that keys stay
  ordered by creation time and the index stays compact.
- The server accepts an identifier from the client only when creating a session,
  and never lets a client choose the identifier of anything else.
- `DELETE` is idempotent by construction: a 404 on the second attempt is treated as
  success by the client.

## D24 — Stale writes are refused with `ETag` and `If-Match`

*2026-08-28*

**Decision.** A response carries an `ETag` derived from the row's version; a write
returns it in `If-Match`; the server answers `412 Precondition Failed` if the
resource has changed since. The alternative — a `version` integer inside the JSON
and a `409 Conflict` — was considered and not adopted.

**Why.** This is the mechanism HTTP already has for exactly this problem, and D21
requires it: a phone can leave the gym with a queued write while the same set is
edited from a browser, and the queued version must not silently overwrite the newer
one. Keeping the version in the protocol rather than in the resource means the
payload stays the data and nothing else, caches understand it, and any HTTP client
in any language already knows the semantics.

**Consequences.**

- DRF has no built-in support, so this is a small mixin of ours, applied to every
  writable view rather than remembered case by case.
- The client must keep the `ETag` it read alongside a queued write, which it does
  anyway since it holds the resource it is editing.
- A 412 is a question for the person, not an error to swallow: the interface has to
  say that the row changed elsewhere and let them choose. An automatic retry that
  drops the `If-Match` would defeat the whole point.
- **A write with no `If-Match` is refused with `428 Precondition Required`.** This
  is what makes the protection part of the contract rather than something each
  client remembers: HTTP has a status code meaning "this request must carry a
  precondition", so a client that omits it gets told, instead of having its write
  applied unchecked. A version field inside the payload has no equivalent — the
  server cannot distinguish a client that chose not to send it from one that does
  not know about it.
- **The same `ETag` makes reads conditional, which is worth more here than the
  writes.** A client sends `If-None-Match` on the session prefetch — the largest
  request the product makes, carrying the plan, the sets and the previous
  performance of every exercise — and gets `304 Not Modified` with an empty body
  when nothing changed. Reopening the app on a gym connection then costs a header
  exchange instead of tens of kilobytes. This is a property of the mechanism, not an
  extra feature to build, and it is the concrete reason to prefer it over a version
  field in the body.

## D25 — Named aggregation endpoints, and one place that computes effective load

*2026-08-28*

**Decision.** The analyses the product offers are a small set of named endpoints,
each answering one question, rather than a generic query interface:

```
GET /api/v1/stats/volume/?from=&to=&group_by=week&by=muscle_group
GET /api/v1/stats/exercise-history/{exercise_id}/?from=&to=
GET /api/v1/stats/personal-records/
```

**Effective load is computed by a single reusable database expression**, not stored
on the row.

**Why named endpoints.** The computation belongs on the server, once, or the web
client and the mobile client will each grow their own version and the two will
disagree about the same history. A generic query interface would also be a
performance and authorization hazard for the same reasons filters are an allowlist.

**Why not store effective load.** It depends on the exercise's load mode and on the
body weight frozen on the session: `total` is the load, `per_side` is twice it,
`bodyweight_plus` is body weight plus the load. Every aggregate needs that formula,
and writing it in five places is how one of them ends up wrong. The two ways to
have it in one place are to denormalize — compute it on write and store it — or to
express it once and reuse the expression.

Storing it is an optimization, and nothing has been measured that asks for one. A
few thousand sets a year is nothing for PostgreSQL to evaluate a `CASE` over, while
a stored value goes stale the moment somebody corrects the body weight on a
session, and the recomputation then has to be remembered in every code path that
touches that field. One function, one test, no duplicated state. If a chart is ever
slow, that will be measured and the denormalization will then have a written
reason — as § Code standards requires.

**Consequences.** The expression lives in `common/` next to the base model, is
tested against every load mode, and is the only thing allowed to know how a load
becomes a number. A chart that needs a new aggregate gets a new named endpoint, not
a query parameter that widens an existing one into a general engine.

## D26 — The OpenAPI document is generated and guarded by CI

*2026-08-28*

**Decision.** The schema is generated from the code with `drf-spectacular` and the
result is committed to `specs/api-v1.yml`. CI regenerates it and fails if it
differs from the committed file.

**Why commit a generated artifact**, which is usually a smell: because it is the
contract the clients generate their types from, and because a diff in a pull request
then shows a change to that contract in the same review as the code causing it.
A schema that only exists inside CI is invisible exactly when it matters.

**Why the CI check is the whole point.** A generated document with nobody comparing
it diverges from the code just like a hand-written one, only more slowly and with
more confidence attached to it. The check is what makes "the documentation is always
current" a fact rather than an intention.

**Consequences.**

- The file name follows the repository's own rules, which the starter kit's
  `overload_api_v1.yml` broke twice: `kebab-case`, and no product prefix on a name
  that never leaves the repository.
- Changing an endpoint means regenerating the schema in the same commit. A failing
  check is not noise: it is the contract telling you that you changed it.
- `specs/` is created by the first endpoint, not before.

## D27 — How volume is counted

*2026-08-28*

Details the volume endpoint of D25.

**Decision.** "Volume" is not one number. The endpoint takes a metric, and answers
four different questions:

| Metric      | What it answers                                              |
| ----------- | ------------------------------------------------------------ |
| `tonnage`   | load times reps: mechanical work done, sensitive to the load |
| `reps`      | repetitions performed, comparable across exercises           |
| `sets`      | the raw count of sets                                        |
| `hard_sets` | sets taken close to failure, RIR at or below a threshold     |

A muscle's share of each is weighted by `ExerciseMuscle.weight`, defaulting to 1.0
for a primary muscle and 0.5 for a secondary one.

**Why more than one metric.** Tonnage is the obvious measure and the least useful
one for comparing exercises: a leg press dwarfs a lateral raise, and it rewards
heavy low-rep work even where the stimulus is smaller. Repetitions are comparable
across exercises whose absolute loads are not. Hard sets are the metric weekly
volume is actually discussed in, and this product can compute it exactly — because
RIR is recorded on every set, which is precisely what a Markdown table cannot add
up. The threshold is a parameter with a documented default, since different people
draw it in different places.

**Why the contribution is weighted.** Without a weight, a muscle that is worked
indirectly by many exercises accumulates absurd volume: the triceps would sum bench
press, chest press, flyes, shoulder press and dips as though each were a triceps
exercise, and the chart would be confidently wrong. Counting only primary muscles
was considered and rejected for the opposite reason: it would report almost no
volume for the triceps and shoulders, which in this program are trained largely as
secondary muscles. A weight on the link is the smallest thing that makes any of the
four metrics defensible.

**Consequences.**

- The muscle groups a set contributes to come from a model of their own,
  `ExerciseMuscle`, rather than a list of values on the exercise.
- Whoever creates an exercise picks its muscles once and can ignore the weights
  entirely; the defaults from the role are the answer for almost every exercise.
- A weight changed later changes past charts, because it is a property of the
  exercise rather than of the session. That is the intended behavior: it corrects an
  attribution rather than rewriting history, and it is the reason the weight is not
  snapshotted the way body weight is.

## D28 — The interface is Tailwind with Radix primitives

*2026-08-28*

**Decision.** Styling is Tailwind. Interactive components — dialogs, menus,
selects, tabs — are built on Radix primitives and kept in the repository as our own
source, seeded from shadcn/ui. MUI, which the author already knows, was considered
and not adopted.

**Why.** The screen this product lives or dies by is the logging screen, and it is
not a form: it is a dense grid of numeric inputs, used with a thumb, one-handed,
between two sets, where tap targets and reachability matter more than any component
gallery. A component library is built to be used the way it was designed, and this
is precisely the case where we would spend the time fighting it. Tailwind compiles
to a small static stylesheet with nothing running at render time, which also matters
on a mid-range Android — MUI's runtime CSS-in-JS does work on every render, and its
Material identity is hard to leave behind without working against the library.

Radix is what keeps this from being a bad trade: focus management, keyboard
handling, `aria` wiring and escape semantics for a dialog or a menu are far harder
to get right than they look, and that is exactly the part not worth writing
ourselves.

**Consequences.**

- The components are ours, in the repository, and so is their maintenance. In
  exchange, changing one is editing a file rather than overriding a library.
- Accessibility is checked at lint time with `jsx-a11y`, because most of what goes
  wrong there is catchable before it ships.
- Tailwind is new to the author. That is a cost in learning, not in quality, and
  § Code standards rules effort out as an argument either way.

## D29 — Server state, and the write queue, live in TanStack Query

*2026-08-28*

> **Amended by D63** on what the service worker precaches: the manifest's
> icons are precached alongside the shell. The single cache of API data
> stands.

**Decision.** Server state is TanStack Query, persisted to IndexedDB. The queue of
writes that D21 requires is the library's paused-mutation mechanism, not ours.
Genuinely client-side state — the running timer, transient interface state — is
Zustand. RTK Query, on top of the Redux the author already knows, was considered and
not adopted.

**There is exactly one cache of API data, and it is this one.** The service worker
precaches the application shell and nothing else: no runtime caching of API
responses. Two caching layers that do not know about each other — Workbox on one
side, TanStack Query and our `ETag` handling on the other — produce the bug where
stale data appears and nobody can tell which layer it came from.

**Why.** The queued write is the most fragile thing in this client, and its failures
are the expensive kind: a set lost in a gym, discovered weeks later, with no way to
reconstruct the number. TanStack Query treats it as a first-class feature —
mutations that cannot run are paused, persisted, and resumed when connectivity
returns, with online detection included. RTK Query does caching and optimistic
updates just as well, but has no persisted offline mutation queue: it would be
`redux-persist` plus middleware of ours, which is the one piece of code we should
least want to own.

**Consequences.**

- Both libraries are new to the author, and Redux knowledge does not transfer. The
  argument is where the risk sits, not what is quicker to learn.
- Persisted mutations need care to be reliable: serializable keys and a registry of
  mutation defaults, so that a mutation resumed after a restart knows what to do.
  That is configuration of a supported mechanism rather than machinery of ours.
- Storage is IndexedDB through a small wrapper, not `localStorage`, which is
  synchronous and capped around five megabytes: it would block the main thread at
  the exact moment a set is being written.
- Almost nothing needs a global store. What would have been "global state" is server
  cache, and it belongs to the query layer.

## D30 — The API client is generated from the schema

*2026-08-28*

**Decision.** Request and response types are generated from the OpenAPI document
of D26 with `openapi-typescript`, and requests go through `openapi-fetch`, a
typed wrapper over `fetch` of a couple of kilobytes. Above it sits one wrapper
of ours, in one place, that knows three things: the CSRF token, `ETag` and
`If-Match`, and how to turn a 412 or a 428 into an error the interface can act
on. Axios was considered and not adopted.

**Why.** This is what makes a generated schema worth generating: a field renamed
or a path changed in the backend **breaks the frontend build**, in the same pull
request as the change. Without it the OpenAPI document is something to read,
which nobody does; with it, it is a check that fires. Axios would add fifteen
kilobytes and no type safety at all.

**Consequences.**

- The wrapper is the only place allowed to talk to the network, so the three
  cross-cutting concerns exist once. A second client would mean a second place where
  `If-Match` can be forgotten, which is the same as not having D24.
- Regenerating the types is part of changing an endpoint, not a separate chore, and
  the CI check of D26 fails when it is skipped.
- Payload keys stay `snake_case` all the way into the components, as the API
  contract requires: the generated types carry the server's spelling, and nothing
  renames them on the way in.
## D31 — The rest timer counts to a deadline

*2026-08-28*

**Decision.** The timer stores the absolute moment it should end and, on every
frame, computes how much is left. It does not decrement a counter on an interval.

**Why.** A timer written as `setInterval` that subtracts a second per tick
**drifts**, because browsers throttle timers in a tab that is not in the
foreground, and every tick that never fires is a second lost for good. With a
deadline, being suspended for ten seconds is harmless: on return the displayed
time is correct. The sound may arrive late, but the count never lies — and given
D15 rests on the timer being usable in the foreground with the screen awake, the
one thing it must not do is quietly disagree with the clock.

**Consequences.**

- **The sound has to be unlocked by a gesture.** Browsers refuse to play audio
  without user interaction, so a file loaded at startup and played when the rest
  ends produces silence. It is preloaded and unlocked inside the tap that starts
  the timer, and that is the only moment it can be.
- **Wake Lock and vibration can be refused.** The interface says it is keeping the
  screen awake, and keeps working when the permission is not granted.
- The timer's own state is client state and lives in the Zustand store of D29, not
  in the query cache: nothing about it belongs to the server until a run is
  finished and its real rest times are written to the sets.
## D32 — The first load has a budget, checked by CI

*2026-08-28*

**Decision.** The initial JavaScript and CSS of the web client stay under 200 KB
compressed, and CI fails when the build crosses it.

**Why.** This is a progressive web app opened on gym wi-fi or on a weak mobile
connection in a basement, and the difference between 200 KB and 800 KB is the
difference between an app that opens and one you think about while changing. A
number like this never gets worse in one step: it gets worse by thirty kilobytes at
a time, each one individually reasonable, and nobody notices until the app is slow
for reasons nobody can point at. A check in CI is the only thing that turns the
budget from an intention into a fact — the same reasoning as the schema check in
D26.

**Consequences.**

- A dependency that does not fit the budget is a decision to take, not a detail: the
  build says no, and the answer is either a lighter library, code that loads on
  demand, or a deliberate entry here raising the ceiling with its reason.
- Routes that are not the logging screen — the program editor, the charts, the
  settings — load on demand rather than in the initial bundle. The screen that
  has to open in a gym is the one the budget protects.
- The number is a starting point, not a law of nature. Moving it is allowed; moving
  it silently is not.
## D33 — pnpm

*2026-08-28*

**Decision.** pnpm is the package manager for every JavaScript workspace in the
repository. npm and Yarn are not used, and the version is pinned in the
`packageManager` field so that every machine and CI resolve the same one.

**Why.** Not speed and not disk, though pnpm wins both. The reason is the shape of
`node_modules`. npm and Yarn classic flatten the dependency tree, which makes a
*phantom dependency* possible: our code can import a package it never declared,
because that package was hoisted to the top level by something else that depends on
it. It compiles, it works, and it is a lie.

The failure mode is what makes this worth a decision. Months later a dependency is
updated and drops the package, or moves to another version of it. Our import breaks
with a module-not-found error, in a file nobody has touched, immediately after an
upgrade that has nothing to do with it — and the cause is invisible in the diff,
which says only that one library went from 5.4 to 5.5. With pnpm each package sees
only what it declared, so that import fails the first time it is written, when
whoever wrote it still knows what they were doing. The same flattening also makes
the installed tree depend on install order, so two machines can differ while
sharing a lockfile.

**And a reason specific to this repository:** it is a monorepo that will hold two
clients. With a flat tree, code in `apps/web` could import a package declared only
by `apps/mobile` and compile without complaint — the quietest possible way to couple
two applications we deliberately kept apart. Under pnpm it is not expressible.

**Why not Yarn.** There is no single Yarn. Yarn 1 has been in maintenance for years
and behaves like npm, phantoms included. Yarn berry defaults to Plug'n'Play, which
is strict and fast but removes `node_modules` entirely, and tools that expect real
files on disk or resolve modules their own way break in ways that leave you
debugging module resolution instead of the product; its zero-install option would
also fill a repository that is going to be public with binary archives. Turn
Plug'n'Play off and berry is an ordinary flat installer with a different lockfile —
the migration paid for nothing.

**Consequences.**

- One lockfile at the repository root covers every workspace, rather than one per
  application.
- `corepack enable` is part of the setup instructions, and CI uses the official
  action rather than installing pnpm by hand.
- A rare package that assumes a flat tree is handled with `node-linker=hoisted` or
  `public-hoist-pattern`, scoped as narrowly as possible and with a comment saying
  which package needed it.
- **The known risk is React Native.** Metro, its bundler, spent years not following
  symlinks, which is precisely how pnpm links packages. Support exists now, but this
  is the best-known point of friction, and it is the thing to verify the day
  `apps/mobile` becomes React Native — not to discover then. If it were a problem,
  `node-linker=hoisted` limited to that workspace is the way out, not a migration of
  the whole repository.
## D34 — The mobile client is React Native

*2026-08-28*

Settles the stack `apps/mobile` was carrying as undecided. It does not change the
order in D15: the web client is still built first.

**Decision.** When the mobile application is built, it is React Native. Flutter and
two native applications were the alternatives.

**Why.** It is the only option that shares anything meaningful with the web client.
The parts of a client that are expensive to get right here are not the screens: they
are the generated types, the HTTP wrapper with its CSRF, `ETag` and `If-Match`
handling, the write queue of D21 and the domain rules — and in React Native those
are the same TypeScript, running unchanged, including TanStack Query and its paused
mutations. With Flutter or with Kotlin and Swift, all of it is written a second
time in another language, and the second implementation diverges from the first in
its bugs rather than in its features. One language across both clients also means
one person can hold both in their head.

**What is not shared, and it is worth being explicit:** the interface. Tailwind and
Radix do not exist in React Native. Choosing React Native does not mean writing one
user interface — it means writing two that share their logic. That is true of every
native option; the others simply share less.

**Why not now.** D15 stands and its reasoning is unchanged: the rest timer does not
force a native client, because a Screen Wake Lock in the foreground matches how the
phone is actually used between sets. And the ergonomics of the logging screen are
still an open question, which is answered by iterating in seconds in a browser —
using the web client from the phone, in a gym — rather than through a
build-and-install cycle. The mobile application is built once that answer is known,
and porting a settled design is mechanical work.

**Consequences.**

- **The client's data logic is plain TypeScript with no framework imports**, so the
  mobile client reuses it whole instead of growing a second implementation. Until
  the second client exists it lives inside `apps/web`, in a directory of its own,
  with that constraint kept by review — a shared package with one consumer would be
  building ahead of need. Extracting it into `packages/` on the day there are two
  consumers is then a move, not a rewrite. This rule was written in D14 and survived
  its supersession by D21; it is restated here because this is now where it belongs.
- **The pnpm and Metro check of D33** happens when the application is created, and
  against the React Native version chosen then.
- The toolchain — Expo with a development build, or bare React Native — is decided
  when the application exists, not before. What is already known is that it must be
  verified against D8: local notifications for the timer, secure storage for the
  token of D18 and biometric unlock must all work without pulling in Play services.
- **iOS is not part of this.** An iOS build needs a Mac or a paid cloud builder and
  an Apple developer subscription, which is a decision of its own on a personal
  project. The friend on an iPhone uses the web client, which exists anyway for
  planning a week and reading charts on a large screen.
## D35 — How the application runs on the server

*2026-08-28*

**Decision.** Three containers under Docker Compose, as D17 requires: Caddy, the
Django application under Gunicorn, and PostgreSQL.

- **Caddy** terminates TLS, serves the compiled web client, and proxies `/api` to
  the application. It obtains and renews certificates by itself.
- **Gunicorn with WSGI**, not ASGI. Nothing here uses websockets or asynchronous
  views, and ASGI would add a way to be wrong for no benefit. It is a change of
  command on the day something needs it.
- **WhiteNoise** serves Django's own static files — the admin and the browsable
  API, which is very little — so that no volume has to be shared between two
  containers to deliver a stylesheet. The single-page application is served by
  Caddy directly.

**Why Caddy.** On a machine administered by one person in their spare time, a
forgotten certificate renewal is an outage that is entirely avoidable, and Caddy
removes the class of problem rather than automating around it.

**Consequences.**

- **The image runs as a non-root user**, and carries no build toolchain: one stage
  installs dependencies with `uv sync --frozen --no-dev`, the final image holds the
  virtual environment and the code. Less weight and less attack surface.
- **The base image is pinned**, not a floating `python:3.13` that changes underfoot.
- **No secret is ever in the image.** Everything comes from the environment at run
  time, from a `.env` file on the host owned by root and readable only by root.
- **Migrations are an explicit deployment step**, never the container entrypoint. A
  container that migrates on every start hides failures, and would race with itself
  the day there is more than one replica.
- A `.dockerignore` exists from the first build. Without one, `.git`, `node_modules`
  and any local `.env` are sent to the daemon and can end up in the image.
## D36 — Images are built by CI and pulled by the server

*2026-08-28*

**Decision.** GitHub Actions builds the container image and publishes it to the
GitHub Container Registry. Deploying is pulling that image on the VPS and
restarting, followed by the migration step of D35. Building on the server was the
alternative.

**Deploys are triggered deliberately** — a manual workflow or a command over ssh —
and never automatically on a push to `master`.

**Why.** What runs in production is then bit-for-bit what the test suite ran
against, rather than a rebuild that happened to produce something similar. The
server needs neither the source code nor a build toolchain, which is both less to
maintain and less to attack. And building on a machine with a gigabyte or two of
memory competes for the resources the application needs while the build lasts.

**Why not automatic.** Not because continuous deployment is wrong, but because
avoiding an accidental release was an explicit requirement: the decision to ship is
a separate act from the decision to merge.

**Consequences.**

- Images are tagged by commit, so rolling back is pulling the previous tag rather
  than reverting code and waiting for a build.
- The registry needs credentials on the VPS, which live in the same root-owned
  `.env` as everything else.
- Only the server image goes through this. The web client is a static build served
  by Caddy, and it travels as build artifacts rather than as a container.
## D37 — Development runs the database in Docker and the application on the host

*2026-08-28*

**Decision.** `docker compose up -d db` gives PostgreSQL; the application runs with
`uv run manage.py runserver` on the machine. Running everything in containers during
development was the alternative.

**Why.** The feedback loop is the thing being optimized: a breakpoint that just
works, an instant reload, and adding a dependency without rebuilding an image. The
parity argument for containerizing development is weaker than it looks here, because
the image is built and exercised by CI on every push (D36) — so it cannot quietly rot
while nobody looks at it, which is the failure that argument is really about.

**Consequences.**

- The database is the same engine and the same major version as production, which is
  the part of parity that matters for D16 and D22: constraints, transactions and
  timezone behavior are exercised for real.
- Anything that differs between the host and the image — a system library, a locale,
  a Python patch version — is caught by CI rather than by a developer, so CI runs the
  suite against the pinned Python of the image.
- `compose.yaml` therefore describes development, and the production stack lives in
  its own file. Two files that say what they are beats one with conditionals in it.
## D38 — The database is backed up off the machine, and the restore is tested

*2026-08-28*

**Decision.** A daily `pg_dump`, encrypted, sent off the VPS, with a retention that
thins out over time. The restore procedure is written down and exercised — once when
it is set up, and periodically after that.

**Why this is the most important entry in the infrastructure section.** The product
exists to be able to look back at what was done. Losing that history is a worse
failure than any bug in it, because a bug can be fixed and a lost year of training
cannot be reconstructed from anything. A single VPS is one disk failure, one mistaken
`docker compose down -v`, or one expired payment away from that.

**And why the restore matters as much as the dump.** A backup that has never been
restored is not a backup: it is a file whose contents nobody has verified. The day it
is needed is the day there is no time to discover that it holds one table, or that
the encryption key is on the machine that died.

**Consequences.**

- The destination is off the VPS. The author's own Raspberry Pi already serves as
  personal cloud storage and is the obvious candidate at no cost.
- The encryption key is not stored on the VPS. A backup that can only be read from
  the machine it was protecting against is decorative.
- The procedure lives with the deployment documentation, not in someone's memory,
  and says how long a restore takes.
- This is set up with the first deployment, not after the first month of real data.
  The window in which there is nothing to lose is exactly the window in which it is
  cheap to get right.

## D39 — What CI checks

*2026-08-28*

**Decision.** One workflow per application, each scoped with `paths:` to its own
folder, and each one a gate rather than a report.

| Workflow       | Checks                                                    |
| -------------- | --------------------------------------------------------- |
| `server-ci.yml` | ruff lint and format, mypy, pytest against a PostgreSQL service, `makemigrations --check`, and the OpenAPI schema regenerated and compared |
| `web-ci.yml`    | eslint, `tsc --noEmit`, vitest, the production build, and the bundle measured against the budget of D32 |
| `release.yml`   | build and publish the image to the registry, on a tag only |

**Two of those are the ones usually missing, and both pay for themselves
immediately.**

`makemigrations --check` fails when a model changed without a migration being
generated. Without it the discovery happens in production, and the error
surfaces on the server rather than on the machine of whoever changed the model —
because locally the database is already in the right shape and nothing looks
wrong.

Comparing the regenerated OpenAPI schema against the committed one is what makes
the promise of D26 true rather than intended, and it is the same check that
breaks the frontend build when the contract moves (D30).

**Two security properties of the pipeline itself**, since security is a priority
and CI is a place people forget to apply it:

- **Third-party actions are pinned to a commit SHA**, never to a tag or a
  branch. A tag can be moved, and an action runs with access to the workflow's
  secrets: pinning is the difference between trusting a version and trusting
  whoever can push a tag.

- **The default `GITHUB_TOKEN` is read-only**, with write permissions granted
  per workflow where they are actually needed.

- Dependency updates are automated, and the tool is chosen by whether it
  understands `uv.lock` — Dependabot if it does, Renovate otherwise. An advisory
  is work, as § Security says, not noise.

## D40 — Branch protection on `master`

*2026-08-28*

**Decision.** `master` accepts changes only through a pull request whose checks
are green. The rules, in the order they matter:

- no direct pushes, and neither force pushes nor deletion of the branch

- the workflows relevant to the change must pass, and the branch must be up to
  date with `master` before merging

- **zero required approvals** — GitHub does not let anyone approve their own
  pull request, so requiring one approval on a project with a single developer
  means nothing can ever be merged again

- squash and merge as the only permitted method, with merge commits and rebase
  merging disabled in the repository settings, so that D5 is enforced by the
  interface rather than remembered

**Why enforce what one person could simply follow.** Because the point of the
workflow in D5 is that the history on `master` stays one commit per issue and
that nothing reaches it without its checks — and a rule that depends on
remembering it at eleven at night, with a small fix that "obviously works", is
not a rule. It is also the requirement stated at the start of the project: no
accidental pushes to what will become production.

**One thing is unverified, deliberately.** Branch protection on *private*
repositories has historically required a paid plan, and whether repository
rulesets change that on the free plan today is not something to write here on
the strength of a recollection. It is checked in the repository's own settings,
and this entry is amended with what is found.

**If it turns out to be unavailable, there are two honest answers.**

- **Make the repository public earlier than planned.** It is going to be public
  anyway, and that also brings unlimited CI minutes and code scanning. This is
  the preferable answer.

- **Accept that the discipline is not enforced**, and add a local `pre-push`
  hook as a net against distraction — while writing down that a local hook
  protects against forgetting, not against deciding, since anyone can pass
  `--no-verify`.

## D41 — Dependency updates: vulnerabilities now, everything else grouped

*2026-08-29*

**Decision.** Dependabot alerts and security updates stay enabled, so a
vulnerable dependency produces a pull request the moment an advisory exists.
Beyond that, routine version updates are the intended state for every ecosystem
— enabled for each one as soon as it can be verified, grouped so that they
arrive as a few pull requests rather than a stream.

**GitHub Actions is enabled first**, because it is the ecosystem with nothing to
wait for: its updates almost never break anything, and D39 requires actions to
be pinned to a commit SHA, which makes updating them by hand impractical.
Without an updater, pinned actions stay frozen at whatever commit was written
and quietly rot.

**The other ecosystems are enabled when their test suite runs in CI.** That is
the condition, not a vague later: with a suite, a dependency bump is a question
the machine answers — the tests pass or they do not. Without one, every bump is
an act of faith and has to be checked by hand, which is how a queue of unread
pull requests starts.

**Why not stay on security fixes alone.** Two failure modes sit on opposite
sides. Never updating has a cost that grows in jumps rather than linearly: the
day an upgrade becomes unavoidable, three major versions arrive together and,
when something breaks, there is no way to tell which one broke it. Updating
everything without reading it has a subtler cost — you become a machine that
clicks merge, which is exactly how a malicious release gets in. And "security
only" is a weaker guarantee than it sounds: an advisory exists after somebody
publishes one, while a great many security fixes ship silently inside ordinary
releases. Staying six months behind means not having those.

**Configuration.**

- **Grouped**: patch and minor updates arrive as one pull request per ecosystem;
  majors come separately, because a major deserves to be looked at on its own.

- **Monthly** for routine updates, with a cap on open pull requests. Security
  updates are neither grouped nor scheduled: they arrive immediately.

- **No auto-merge on a dependency pull request**, even when the suite is green.
  The review is the point, and a compromised release is precisely what an
  automatic merge would wave through. Auto-merge is enabled on the repository
  for our own work waiting on CI, which is a different thing.

**Consequences.**

- `.github/dependabot.yml` arrives with the first workflow, since today there is
  no manifest of any kind to scan. The Docker base image joins when a
  `Dockerfile` exists.

- Whether Dependabot understands `uv.lock` and pnpm lockfiles is verified when
  those files exist; Renovate is the alternative if it does not.

- A deliberate review of dependencies stays in the release routine as a
  backstop. Automation reports what changed; it does not decide that the project
  should move.

## D42 — Public for the platform, not yet open to contributions

*2026-08-29*

> **Amended by D43** on one point: the licence is AGPL-3.0-or-later, not MIT.
> The position on contributions below stands.

**Decision.** The repository is public because of what GitHub gives a public
repository — branch protection through rulesets, unlimited Actions minutes, code
scanning, secret scanning — and not as an invitation to contribute. There are no
contributor rules, no `CONTRIBUTING.md` and no issue templates for outsiders,
and none are owed until the project is worth someone's time. The MIT license of
D4 stands.

**Why this is a position and not an oversight.** A public repository normally
signals "help welcome", and answering that signal properly costs attention:
reviewing patches, explaining decisions, keeping a contribution guide honest.
That attention is better spent building the thing until it is usable. Being
explicit about it is also kinder than silence, which lets someone spend an
evening on a pull request nobody asked for.

**The licensing consequence worth knowing now.** Copyright arises automatically
and belongs to the author; no registration is involved. Being the sole copyright
holder is what makes relicensing possible at will — and that freedom ends at the
first external contribution accepted, because its author holds copyright on
their patch under whatever license was in force. So the moment to reconsider
MIT, in favour of AGPL or anything else, is **before accepting the first outside
pull request**, not when the project feels mature.

**Consequences.**

- Nobody can write to this repository regardless of the license: the owner is
  the only account with write access, the ruleset of D40 blocks direct pushes
  even for them, and workflows from a fork's pull request need approval before
  they run. A license governs what someone may do with a copy; repository
  permissions govern who may write here. They are unrelated.

- An outside pull request, if one ever arrives, is a decision and not an
  obligation — and it is also the moment the licensing window closes, so it gets
  considered as both.

- When the project does open up, contributor rules, a code of conduct and issue
  templates are written then, with a new entry superseding this one.

## D43 — AGPL-3.0-or-later

*2026-08-29*

Supersedes D4.

**Decision.** The licence is the GNU Affero General Public License, version 3 or
later. `LICENSE` carries the plain text so that the platform detects it; the
copyright notice lives in `README.md`.

**Why the change.** D4 chose MIT and named the trade-off it accepted: someone
could run a modified Overload as a service without publishing their changes. On
reflection that is the outcome the author would mind, and AGPL's section 13 is
the one clause that prevents it — a modified version offered to users over a
network has to offer them its source. For a self-hosted training log this costs
nothing: the author runs their own instance and already publishes everything.

**"or later" rather than "only"** so the project is not pinned to a licence
version forever by someone who will not be tracking licence politics. It is what
the FSF recommends.

**Consequences.**

- **The running application has to offer its source to the people using it.**
  This is a product requirement created by the licence, not paperwork: a link to
  the repository in the interface — a footer, an about screen — satisfies
  section 13, and it is the kind of thing that is trivial to add now and
  embarrassing to discover later.

- **Distributing through Apple's App Store becomes impractical.** Apple's terms
  have long been held to conflict with the GPL family, and AGPL applications are
  effectively not distributable there. Today this costs nothing: D34 makes the
  mobile client Android, and D9 distributes it through a self-hosted F-Droid
  repository. But it closes a door that was already expensive, and if iOS
  distribution is ever wanted the licence is part of that decision rather than a
  detail discovered inside it.

- **The stack is compatible.** Django is BSD-3, React and most of the JavaScript
  libraries are MIT, PostgreSQL has its own permissive licence — all can be
  combined into an AGPL work. What could not is a GPL-2.0-only dependency, of
  which there are none; checking this becomes part of adopting a dependency, and
  § Code standards now says so.

- **No per-file licence headers.** The `LICENSE` file and the notice in the
  README are the statement. Headers in every source file are the FSF's
  recommendation and would be noise in a repository with one author; this is a
  deliberate choice rather than an omission.

- Relicensing remains possible while the author is the sole copyright holder,
  and D42 records where that window closes.

## D44 — A pull request title does not carry the issue number

*2026-08-29*

Amends D5.

**Decision.** A pull request is titled with the sentence describing the change,
and nothing else. The issue is linked by `Closes #<issue>` in the body.

**Why.** D5 asked for `#<issue> <issue title>`, and GitHub appends the pull
request's own number to the squashed subject. The first merge under this
workflow produced `#1 Write down the rules and policies settled while setting up
the repository (#2)` — two numbers, one of which a reader has to identify by
elimination a year later. Dropping the prefix gives `Title (#2)`, and nothing is
lost: `Closes` links the issue and the pull request in both directions, and
GitHub shows the link from either side.

**Consequences.** The subject on `master` names the pull request rather than the
issue, so finding the issue is one click from the commit instead of zero. That
is the price, and it buys a subject that reads as a sentence.

## D45 — The backend's stack and layout

*2026-08-29*

**Decision.** Python 3.13, Django 5.2 LTS and Django REST Framework. The import
package is `overload`, under `src/`. Settings are three modules — `base`,
`local`, `production` — with everything that differs between environments read
from the environment through `django-environ`. The Django applications are
`common`, `accounts`, `exercises`, `programs`, `workouts` and `timers`.

**Why an LTS rather than the newest Django.** § Code standards asks for the
long-term-support line, and this is where it first applies: 5.2 is supported
into 2028, so for two years the upgrades are security-only. On a project worked
on in bursts, with weeks of silence in between, a non-LTS line means meeting a
forced migration on the day you sat down to write a feature. Whether a newer LTS
exists is checked when the application is scaffolded, not assumed from this
entry.

**Why `src/`.** Without it the package is importable from the working directory,
so the test suite can pass against the source tree while the installed package
is broken — a misconfigured `pyproject.toml` stays invisible until something
else installs it. With `src/`, the only way to import `overload` is to have
installed it, so the tests exercise what will actually ship.

**Why `django-environ`** rather than reading `os.environ` by hand or adding a
settings framework: it is what the ecosystem already uses, it adds no concepts,
and it is the boring option § Code standards asks for.

**A trap worth more than the rest of this entry.** The application holding
workout sessions **cannot be called `sessions`**: the label collides with
`django.contrib.sessions` and Django refuses to start with an error that talks
about something else entirely. Hence `workouts`, which also agrees with the
naming already used elsewhere — the model `WorkoutSession` and the endpoint
`/api/v1/workout-sessions/`.

**Where this lands.** When `apps/server` is created it brings its own
`AGENTS.md`, as § Adding to this repo requires, carrying the commands, the exact
pinned versions, the test layout and the conventions. This entry keeps the
reasoning, which is the part an `AGENTS.md` should not have to repeat.

## D46 — The web client's remaining toolchain

*2026-08-29*

**Decision.** The choices not already settled by D28 (Tailwind and Radix), D29
(TanStack Query and Zustand), D30 (the generated client), D32 (the bundle
budget) and D33 (pnpm):

- **Vite** as the build tool and dev server.

- **React Router** for routing. TanStack Router gives typed routes, and on ten
  routes that does not repay learning a second router; React Router is what
  anyone already knows.

- **react-hook-form with zod** for the real forms — registration, the program
  editor. Not for the set grid, which is inline numeric inputs where a form
  manager is weight for nothing.

- **react-i18next** with JSON catalogues, English as the source language and
  Italian as a translation, per D7. Numbers, dates, weights and durations are
  formatted through `Intl`, never assembled by hand.

- **vite-plugin-pwa** for the manifest and the service worker, whose caching is
  limited to the application shell by D29.

- **idb-keyval** for IndexedDB, which is where D29 puts the persisted query
  cache and the write queue.

- **Vitest with Testing Library and MSW.** MSW is the one worth arguing for: it
  intercepts at the network layer, so the write queue of D21 becomes testable by
  making the fake network fail — which is the behaviour most worth testing and
  the hardest to reach any other way.

- **ESLint and Prettier, with `jsx-a11y`.** Biome would be one faster tool for
  both jobs, but most accessibility mistakes are catchable at lint time and that
  plugin ecosystem is where they are caught.

**Versions are pinned when the application is scaffolded**, following the
long-term-support lines § Code standards asks for — Node's LTS included.

**Where this lands.** When `apps/web` is created it brings its own `AGENTS.md`
with the commands, the pinned versions, the folder layout and the definition of
done. This entry keeps the reasoning behind each pick.

## D47 — Python 3.14, and UUIDv7 from the standard library

*2026-08-29*

Amends D45 on the Python version. The rest of D45 stands, Django 5.2 LTS
included — the check that entry asks for was carried out and is recorded below.

**Decision.** The backend runs Python 3.14, not the 3.13 D45 recorded. UUIDv7,
which D19 requires for every primary key, comes from `uuid.uuid7()` in the
standard library: the project adopts no dependency and writes no helper of its
own for it.

**Why the version moved.** D45 named 3.13 before anything was installed, and
scaffolding the application is when a version pin gets checked rather than
inherited. The check changed the answer for one concrete reason: `uuid.uuid7()`
entered the standard library in 3.14. On 3.13, every primary key in the product
would have needed either a third-party package for a single function or fifteen
lines of RFC 9562 implemented here, with tests of its own for the version and
variant bits and for monotonicity. Neither is expensive, and both are avoidable
— § Code standards says not to add a dependency for what the stack already does,
and the least code is the code that is not written.

**Why this is not the reckless version of that argument.** The instinct
§ Code standards encodes — prefer the widely used option, because other people
have already found its bugs — was checked rather than assumed:

- Django 5.2 LTS has declared support for Python 3.14 since 5.2.8, released
  2025-11-05, so the support is nine months old rather than new.
- The whole dependency set resolves and installs from binary wheels on 3.14:
  psycopg 3, argon2-cffi — whose bindings ship abi3 wheels declaring 3.14 and
  3.15 — django-environ, pytest, ruff, mypy and django-stubs.
- DRF and drf-spectacular declare 3.14 too. They are checked here although D26
  defers them to the first endpoint, because finding that gap after the first
  migration is written would be an expensive place to find it.
- `python:3.14.7-slim` exists, so D35's pinned base image is available.

**And the Django check D45 asked for.** 5.2 is still the current long-term
support line: 5.2.17 at the time of writing. 6.0 and 6.1 are not LTS releases;
the next one is 6.2, due April 2027. D45's choice is unchanged and is pinned as
it stands, bounded to the 5.2 line in `pyproject.toml` rather than left to
resolve upward.

**Consequences.**

- Python 3.14 reaches end of life in October 2030 against 3.13's October 2029.
  That matters more than a year sounds: it covers the whole life of Django 6.2
  LTS instead of ending inside it, so the two migrations do not collide.
- The interpreter is managed by uv and pinned in `apps/server/.python-version`,
  not taken from the machine.
- **What would overturn this:** a dependency the project needs that publishes no
  wheel for 3.14. The answer then is not a retreat to 3.13 — which will be older
  still — but a look at whether that dependency is the right one.

## D48 — Usernames and email addresses are stored in lower case

*2026-08-29*

Amends D19, and the `User` row of the table in D22. Both enforced
case-insensitivity with a functional unique index over the value as it was
typed; the value as typed is what changes here.

**Decision.** `username`, `email` and `pending_email` are lowercased on their
way into the database and stored that way. Uniqueness is then an ordinary
unique index on the column, and a `CHECK` refuses any row whose value is not
already lower case. The `LOWER(...)` unique indexes are withdrawn.

**Why.** D19 and D22 asked the right question — `Alex` and `alex` must not
become two accounts with two public URLs — and answered it by leaving both
spellings storable and forbidding the collision. Storing one spelling answers it
one step earlier: there is only ever one form of a handle, so nothing downstream
has to remember to compare case-insensitively.

That "nothing downstream" is the concrete gain rather than a tidiness argument,
because something downstream had already forgotten. Django's `ModelBackend`
fetches a user with an exact match, so under the previous design a person could
have failed to sign in with their own handle in the wrong case, while the
database went on treating the two as one account. Every future lookup was
another chance to make the same mistake, and each one would have looked correct
in review.

**What is given up, and where it already went.** The capitalisation someone
chose. `AlexSmith` comes back as `alexsmith`, and a handle in a shared URL loses
the shape its owner gave it. That cost was already paid: D19 separates the
handle from `display_name` precisely so that the name a person wants shown is
not the same string as the one that has to be unique and URL-safe. Nothing
normalises `display_name`.

**Where the lowercasing happens, and why not in the obvious place.** In the
field — `LowercaseCharField` and `LowercaseEmailField` in `common` — rather than
in the manager or a serializer. The field normalises in `pre_save`, so every
write is covered including `objects.create()` and `bulk_create()`, and in
`get_prep_value`, so a lookup is normalised too and `filter(username="Alex")`
finds `alex`. Normalising in the manager would leave both of those outside it,
which is the same gap D22 exists to close.

**Consequences.**

- The database holds the invariant rather than trusting the convention:
  `CHECK (username = LOWER(username))`, and the same for both address fields. A
  path that writes a capital letter fails loudly instead of quietly creating a
  second account.
- Two indexes leave the user table. A plain unique index on a column that can
  only hold lower case *is* a case-insensitive one.
- **The local part of an email address is case-sensitive in RFC 5321, and this
  treats it as if it were not.** Every mail provider in practice does the same,
  and D19 had already decided that two addresses differing only in case are one
  address. This only moves where that is decided, from the index to the column.
- A lookup normalises its argument, which is deliberate and is the point, but it
  does mean `filter(username__contains="A")` searches for `a`. On a column that
  cannot contain a capital letter that is the only useful reading.
- Nothing is deployed and no row exists, so this belongs in the first migration
  rather than in one that alters it. D19's warning is about `AUTH_USER_MODEL`
  and the primary key, neither of which moves.

## D49 — The gate runs on every pull request and decides for itself whether to work

*2026-08-30*

Relaxes a consequence of D1, and is what makes D40 enforceable.

**Decision.** `server-ci.yml` no longer filters its triggers with `paths:`. It
runs on every pull request, asks `git diff` whether anything in its scope
changed, and skips its own steps when nothing did. The check therefore always
reports, which is the condition for making it a required status check on
`master`.

**Why.** D40 requires the relevant workflows to pass before `master` accepts
anything, and the ruleset was not enforcing it. Adding the rule to the ruleset
looked like one API call; it would have broken the repository. GitHub does not
treat a workflow skipped by path filtering as passed — it leaves the check
pending — so a required check that never reports blocks a pull request for good.

This was not a hypothetical. The pull request that corrected three sentences in
the documents touched nothing under `apps/server`, produced no run and no check
at all, and would have been unmergeable from the moment the rule was added.

**Why not the two alternatives.** GitHub documents a companion workflow: a
second file with the same check name, triggered on the inverse paths, doing
nothing and succeeding. It works, and from then on two files have to agree about
one list of paths for ever — and the day they quietly disagree, the gate is off
and green. `dorny/paths-filter` does the whole job in one step, and it is a
third-party action inside a workflow holding a token; D39 pins actions to a
commit SHA precisely because that is a real surface, and a `git diff` is not a
problem worth a dependency.

**Why the condition is on the steps and not on a second job.** A job skipped by
`if:` reports a conclusion of `skipped`, and whether that satisfies a required
check is a question with more than one answer depending on where you read it.
Conditional steps inside one job never raise the question: the job runs, and it
reports success. When the safe answer is also the simple one, the uncertainty is
not worth resolving.

**Consequences.**

- A runner starts for every pull request, including one that only touches a
  document — about ten seconds, plus the PostgreSQL service, which cannot be
  made conditional. That is what a check that always reports costs, and it is
  small.
- D1's consequence, that CI is scoped per app so a change to one does not run
  everything, now lives inside the job instead of in the trigger. It is still
  per app: the scope is one list of paths in one step, and `apps/web` will bring
  its own workflow with its own list.
- **The scope check fails safe.** When it cannot work out what to compare
  against, it runs everything. A gate that skips itself because it got confused
  is worse than a slow one.
- The `master` ruleset gains `required_status_checks` with
  `strict_required_status_checks_policy`, which is the other half of D40 — "the
  branch must be up to date with `master` before merging" — and was until now
  being done by hand.

## D50 — Dependabot moves the lock file, never the manifest

*2026-08-30*

Refines D41.

**Decision.** The uv ecosystem is configured `versioning-strategy: lockfile-only`.
Dependabot moves `uv.lock` within the ranges declared in `pyproject.toml`, and
never rewrites those ranges.

**Why.** D41 switched routine updates on, and within minutes of the first run
Dependabot proposed taking the project off Django's long-term-support line — the
thing D45 decided and D47 re-checked two days earlier. Not by accident, and not
a bug: the upper bound in

```toml
# Django alone carries an upper bound: D45 puts this project on the LTS
# line, and 6.x is a feature migration rather than a security release.
"django>=5.2,<6.0",
```

is not a constraint Dependabot obeys. It is a line Dependabot edits. The pull
request rewrote it to `>=6.1,<7.0` and left that comment sitting above it,
explaining a policy the constraint no longer expressed.

The lesson is larger than Django. **A range in a manifest is where this project
says what it is willing to run**, which makes it a decision like any other in
this file. A tool that rewrites one turns every such decision into a default
that lasts until the next time the tool runs — and the pull request that does it
looks exactly like the twenty harmless ones around it.

**What it costs.** A dependency whose declared range excludes a new major is
never proposed at all, so nobody finds out it exists. Here that is precisely one
dependency, and precisely the intention: Django's line is chosen, and moving to
the next LTS is a decision with an entry here rather than a pull request on a
Tuesday. Everything else declares a floor and no ceiling, so a new major of
psycopg or argon2-cffi is still inside its range and still arrives to be read —
which is the half of D41's argument about never updating that this must not
break.

**Consequences.**

- The two open Dependabot pull requests are closed rather than merged. One
  leaves the LTS line; the other raises a floor to match the lock, which is a
  bot editing a policy file for no gain at all.
- **Security updates are unaffected.** They are a separate mechanism, neither
  grouped nor scheduled, and they will widen a manifest when a fix requires it.
  This constrains the routine half only.
- The day the project moves to Django 6.2 LTS, the bound is edited by hand, in
  the change that does the migration, with an entry here. That is the intended
  amount of friction, and it is the same amount D45 already implied.
- `uv` supports this strategy — checked in GitHub's own documentation source
  rather than assumed, because the configuration is validated only on the
  default branch and a wrong value would have disabled Dependabot's version
  updates entirely, silently, on both ecosystems.

## D51 — Argon2 is sized for the machine that has to run it

*2026-08-30*

Details D19, which chose Argon2id and left its cost parameters at Django's
defaults.

**Decision.** The password hasher declares its own parameters:
`memory_cost=47104` (46 MiB), `time_cost=1`, `parallelism=1`. Django's defaults —
100 MiB, `time_cost=2`, `parallelism=8` — are not used.

**Why.** D17 targets a VPS of around five euros a month with one or two
gigabytes of memory. Django's default allocates **100 MiB for every password
verification**, and eight lanes of parallelism cannot do anything useful on one
or two vCPUs; they are overhead.

The number that matters is not the memory of a successful sign-in, it is the
memory of a *failed* one. A verification costs the same whether the password was
right or wrong, so anyone who can reach the endpoint can spend 100 MiB per
request without knowing a single credential. Three Gunicorn workers verifying at
the same time is 300 MiB, before Django and before PostgreSQL. **A password
hasher is a deliberate amplifier, and the sign-in endpoint is what points it at
the internet** — which is why this is settled in the change that publishes that
endpoint, and not earlier: until now the only consumer was the admin, used by
one person.

**Why these numbers.** They are one of the pairs OWASP publishes for Argon2id,
so this is a documented configuration rather than one invented here. Measured
locally, five hashes each:

| Parameters                           | MiB per hash | ms per hash |
| ------------------------------------ | -----------: | ----------: |
| Django default — m=100 MiB, t=2, p=8 |          100 |          28 |
| **m=46 MiB, t=1, p=1**               |       **46** |      **23** |
| m=19 MiB, t=2, p=1                   |           19 |          14 |
| m=45 MiB, t=2, p=1                   |           45 |          39 |

Less than half the memory for about the same time, and it is still Argon2id —
resistance by construction rather than by iteration count, which is the whole
reason D19 chose it over PBKDF2.

**Consequences.**

- **The choice is reversible, and cheaply.** Django compares the parameters of a
  stored hash against the configured hasher and rehashes on the next successful
  sign-in, which is the same mechanism that migrates PBKDF2 to Argon2 and is
  already covered by a test. Measuring on the real machine and moving these
  numbers later costs nothing.
- The numbers should be measured on the VPS rather than inherited from this
  table, which was produced on a developer's laptop. That is a task for the
  first deployment, not a reason to guess differently now.
- The hasher is ours, so it is a class in `accounts` rather than a settings
  string, and the parameters are visible next to the reason for them.

## D52 — The rate limiter keeps its counters in the database

*2026-08-30*

Follows from D20, which requires the sign-in endpoint to be rate limited from
the first release, and constrained by D17, which keeps the runtime small.

**Decision.** Throttling goes through Django's cache framework with
`django.core.cache.backends.db.DatabaseCache` — a table in PostgreSQL. Not the
default `LocMemCache`, and not Redis.

**Why not the default.** A limiter counts, and the count has to be visible to
every process that answers a request. Gunicorn (D35) runs several workers, and
`LocMemCache` is a dictionary inside one process, so each worker counts only
what it happened to see. With three workers a limit of five per minute is really
up to fifteen, it is not deterministic because it depends on how requests
happened to land, and it changes silently the day the worker count does.

**That is the objection, and it is not that the limit is loose.** It is that the
limit says one thing and does another — the same failure D22 avoids by putting
invariants in the database rather than in a serializer. A security control
nobody can state the value of is not a control.

**Why not Redis.** It is the usual answer and it would work. It is also a
process and something like fifty to a hundred megabytes on a machine that has
one or two gigabytes, to count a handful of sign-in attempts. D17 describes a
deliberate progression towards heavier infrastructure, and a counter is not the
thing that should trigger it.

**Why not the reverse proxy.** Caddy's rate limiting is not in the standard
build, which costs the operational simplicity D35 bought with it. More
importantly a proxy cannot see the request body, so it can limit by address and
by path but never by submitted username — and the per-username limit is exactly
what protects one account from being guessed at from many addresses.

**What it costs.** Two queries per throttled request, against the primary
database. Measured against what it sits next to — a 23 ms Argon2 hash (D51) and
a network round trip — it is noise, and the throttle is only on the
authentication endpoints rather than on the whole API.

**Consequences.**

- The cache table is created by a migration rather than by the documented
  `createcachetable`, so it arrives with the `migrate` that D35 already makes an
  explicit deployment step instead of being a second command to remember. That
  is a deliberate departure from the documented route, for the reason that a
  step which has to be remembered is a step that will one day be skipped.
- **A per-address limit behind a reverse proxy needs `NUM_PROXIES`.** D35 puts
  Caddy in front, so Django sees the proxy's address and every client would
  share one bucket: useless if the limit is loose, a self-inflicted denial of
  service if it is tight. This carries the same caveat already written beside
  `SECURE_PROXY_SSL_HEADER` — it is safe only because the proxy rewrites the
  header on every request, and an application exposed directly would let anyone
  choose the address they are counted under.
- When a real caching need appears — the aggregations of D25, the session
  prefetch of D21 — a database cache is the wrong tool for that volume, and that
  is the moment Redis gets its own entry. This decision does not pre-empt it.

## D53 — TypeScript 5.9 and ESLint 9: the newest versions with nothing unsupported

*2026-08-30*

> **Amended by D62** on its rule: an unmet peer range is allowed where a check
> fails if the package stops working, and the versions below have moved to
> TypeScript 6.0 and ESLint 10. The reasoning about silent failure stands; the
> amendment rests on it.

Pins two of the versions D46 left to be chosen when `apps/web` was scaffolded.

**Decision.** TypeScript 5.9.3 and ESLint 9.39.5 — not the current TypeScript
7.0.2, and not the current ESLint 10.9.1.

**Why.** They are the newest versions that every dependency of this client
declares support for. The check was worth running rather than reasoning from
release notes, because "prefer the latest" would have been wrong twice:

| Dependency                    | Declares                          | Rules out              |
| ----------------------------- | --------------------------------- | ---------------------- |
| `typescript-eslint` 8.68.0    | `typescript >=4.8.4 <6.1.0`       | TypeScript 6.1 and 7   |
| `openapi-typescript` 7.13.0   | `typescript ^5.x`                 | TypeScript 6 as well   |
| `eslint-plugin-jsx-a11y` 6.10.2 | `eslint ^3 \|\| … \|\| ^9`        | ESLint 10              |

The intersection is TypeScript 5.x and ESLint 9.x. On that pair
`pnpm peers check` reports nothing unmet; on the pair taken from the release
notes it reported all three.

**Why an unmet peer range is not acceptable here, when often it is.** A
declaration that lags reality is common and usually harmless. What makes these
different is that the tools they constrain are the ones whose failure is silent.
`typescript-eslint` is how ESLint understands TypeScript at all, and D46 chose
ESLint over Biome for one stated reason: that most accessibility mistakes are
catchable at lint time and that plugin ecosystem is where they are caught. A
linter running against an unsupported compiler does not crash — it stops
reporting, and stopping reporting is indistinguishable from having nothing to
report.

`openapi-typescript` is the opposite case, and worth separating out rather than
lumping in: it is a generator whose output is checked by `tsc` immediately
afterwards, so an incompatibility there is loud. It is not the reason for this
decision. It simply narrows the range further at no cost.

**Consequences.**

- **The rule this establishes**, since TypeScript publishes no long-term-support
  line and § Code standards' usual instruction therefore has nothing to point
  at: the version this project runs is *the newest with no unmet peer range*.
  That is a fact anyone can check with one command, rather than a judgement that
  has to be argued each time.
- **The range in `package.json` is where the constraint lives**, not the exact
  version: `typescript ^5.9.3` and `eslint ^9.39.5` say "anything the peers
  accept", so a patch or a minor still arrives on its own while the major that
  would break the linter cannot. That is the same reasoning as D50 — a range in
  a manifest is a policy — and it is what `versioning-strategy: lockfile-only`
  then protects.
- The condition that overturns it is narrow and worth watching:
  `typescript-eslint` widening its range, and `jsx-a11y` declaring ESLint 10.
  Either is a version bump and a run of the suite, not a migration.
- Being on TypeScript 5 while 7 exists means not having the native compiler's
  speed. On a codebase this size that is not measurable, and D32's budget is
  about the bundle that ships rather than the time it takes to build it.

## D54 — In development the client and the API share an origin, through a proxy

*2026-08-30*

Follows from D18, which rests on that sharing and does not say how development
achieves it.

**Decision.** Vite's development server proxies `/api` to Django. The browser
sees one origin. `django-cors-headers` is not added.

**Why.** D18 says "the web client and the API share an origin", and everything
about the session cookie depends on it: `SameSite=Lax`, an `HttpOnly` cookie the
client never reads, and a `csrftoken` cookie the client does read and returns in
`X-CSRFToken`. In production the reverse proxy of D35 makes that true. In
development Vite serves on one port and Django on another, which is a different
origin, and those three mechanisms are precisely the ones that behave
differently across one.

**The argument is not that CORS is hard.** It is that CORS in development and
same-origin in production means the mechanism most likely to be got wrong is
exercised in one shape locally and a different shape in production — so a bug in
it can only appear in the place where nobody is watching, and cannot be
reproduced in the place where it would be debugged. A proxy makes development
wrong in the same ways production would be wrong, which is the only kind of
fidelity worth paying for.

**Consequences.**

- The client's API base is a relative path, never a host. Nothing in the client
  knows where the backend is, which is also what makes it correct in production
  without a build-time variable.
- The proxy target is the one thing that differs between machines, and it is
  read from the environment with a default of the port `manage.py runserver`
  uses.
- **If the frontend is ever served from a different origin** — a CDN, a separate
  static host — this entry and D18's escape hatch are reopened together, because
  that is a change to authentication rather than to deployment.

## D55 — The bundle ceiling moves to 300 KB, and stays a failing check

*2026-08-31*

Amends D32, which set it at 200 KB and said in the same breath that moving it is
allowed and moving it silently is not.

**Decision.** The ceiling is 300 KB compressed. The check still fails the build.

**Why.** D32's number was chosen before there was a client to measure, which is
the honest description of every number chosen that way. It is not currently
binding — the login page is 131 KB, and the pieces still to come that land in the
*initial* load are small: a router, a store, an IndexedDB wrapper, the persisted
query cache.

But "not currently binding" is a poor reason to leave an unmeasured number
standing between the work and a decision about a dependency, and the two ways of
being wrong do not cost the same. A ceiling that is too generous costs some
kilobytes nobody notices. One that is too tight costs an argument about a library
in the middle of building a screen, at the moment when the least is known about
whether the library is worth it — and it invites the answer this project should
never reach for, which is to quietly stop looking at the number.

**What is deliberately kept.** The check still fails the build. D32's argument
for that is untouched and is the whole value of a budget: it gets worse thirty
kilobytes at a time, each one individually reasonable, and only a failing check
turns the number into a fact rather than an intention. **Raising a ceiling is not
the same as removing one**, and the difference is that this entry exists.

**What will settle the real number.** A measurement, not a judgement: the primary
user's own phone, on the wireless network of the gym they train in, opening the
screen that matters. D15 already requires that visit for the timer's foreground
assumption, and this is a second thing to bring back from it. Until then 300 KB
is insurance rather than a target, 131 KB is the number to compare against, and
the entry that raises the ceiling again has to say what the increase bought.

**Consequences.**

- Routes other than the logging screen still load on demand, per D32. The ceiling
  protects the initial load; it does not license putting the charts inside it.
- The check prints its per-file breakdown on every run, so the trend is visible
  without anybody going to look for it. That is what makes the difference between
  a ceiling and a cliff.

## D56 — Only a staff account may invite, and an invitation is a POST

*2026-08-31*

Reverses one consequence of D10 and records a second departure from
§ The API contract's rule about writes.

**Decision.** Issuing an invitation requires `is_staff`. It is a
`POST /api/v1/invitations/`, not a `PUT` addressed by a natural key.

**Why only staff.** D10 said anyone already inside could issue one, on the
reasoning that the users are all known to each other. In practice the instance is
for one person and a few friends, and the friends have no reason to bring
anybody: whoever wants to add someone is the same person who runs the server.
Leaving the ability with everybody is surface with no purpose, which is the
argument § Security makes about a route nobody uses — and here it is a capability
nobody uses.

**Why `is_staff` and not a field of our own.** Because it **grants nothing that
flag did not already carry**. `is_staff` means "may open the Django admin", and
the admin's own user form creates accounts directly. Gating invitations on it
therefore introduces no new privilege boundary: it reuses the existing one, and
the set of people who can add an account to this instance does not change. A
dedicated `can_invite` field would be a second boundary to keep in step with the
first, and a per-person capability of exactly the kind D12 declined to build.

**The condition that would overturn it**, stated so that the next person does not
have to guess: somebody who should be able to invite *without* the admin, or open
the admin without inviting. That is the day for a model permission —
`PermissionsMixin` is already on the user and makes one available — and it is a
small change, because the check lives in one place.

**Why a `POST` and not a `PUT`.** § The API contract requires a write to be a
`PUT` to the address of its resource, and D23 forbids a client choosing an
identifier for anything but a session. Those two together leave no `PUT` to make.

The rule's own reasoning is what settles it. It exists because of D21: a client
whose connection dropped cannot tell a request that never arrived from one whose
answer was lost, so it retries, and only an idempotent write survives that
without duplicating data. An invitation is issued from a sofa, on a working
connection, by the one person who administers the instance — not from a phone in
a basement gym with a queue behind it. And a duplicate invitation costs nothing:
it is revocable, and one of the two simply expires unused.

**Consequences.**

- The rule now has two recorded exceptions — authentication, and this — and both
  are cases where D21's queue is not in the picture. That is the test to apply to
  the third: **not** "is this a resource", but "could a client be replaying this
  from a queue".
- A retried issue request does create two invitations. Both are listed, both are
  revocable, and neither is a wrong row in anybody's history, which is the
  failure D21 actually cares about.
- The consequence of D10 that this reverses is the only one; the rest of D10 —
  no public registration, the link travelling through whatever chat the two
  people already use, the instance closed by default — stands unchanged.

## D57 — Mail is the one place the server owns the words

*2026-08-31*

Amends § Localization, which reads as though the server never produces copy.

**Decision.** An email is rendered from a template per language,
`verify-email.<locale>.subject.txt` and `.body.txt`, chosen by the `locale` on
the recipient's profile. Django's `gettext` machinery — `.po` catalogues,
`compilemessages`, a step in CI to check they compile — is not adopted.

**Why the server has to own them at all.** § Localization says the API sends
identifiers and values and the client decides the words, and that holds for every
endpoint: an error carries a `code`, never a sentence. Mail is the case the
principle does not cover, because there is nothing on the other end to translate
it. The server has to produce a sentence, in a language, and the language it
should use is already on the profile — which is one of the reasons `locale` is a
field rather than a browser header.

**Why a template per language and not `gettext`.** It is the smallest machine
that solves the problem. One message, two languages, two files each: adding a
language means adding files, which is the same discipline the client's catalogues
already have. `gettext` brings an extraction step, a compile step, a binary
artefact to keep out of the repository or in it, and a CI check that the
catalogues still compile — for a single message.

**And the honest counter-argument**, since § Code standards asks for the
condition that would overturn a choice: the day these messages number ten,
`gettext` was the right answer from the start, because a translator wants one
catalogue and not thirty files. That day the migration is mechanical, and it will
be made knowing how many messages there actually are rather than guessing now.
The condition to watch is the count.

**Consequences.**

- **A missing template is a failure, not a fallback to English.** A person who set
  their language to Italian and received English would have been told, quietly,
  that the setting does not work. The renderer raises, and there is a test that a
  template exists for every language the client offers.
- The subject and the body are separate templates, which is what Django's own
  password-reset machinery does. One file whose first line is the subject would be
  shorter and would need a comment explaining it.
- § Localization gains a sentence saying this, so that the next person does not
  read "the client decides the words" and wonder how mail happens.
- Nothing about the client changes. It still receives codes and never sentences.

## D58 — An agent carries an approved change through to `master`

*2026-12-21*

Changes § Rules for agents, which kept merging for the developer, and
§ Working on a change, which let a small change go ahead without a plan.

**Decision.** Before any change, an agent designs the work and presents it: the
approach, what it deliberately leaves out, the tests it will write, the
trade-offs. Nothing is implemented until the developer approves that plan, and
that holds for a one-line fix too. Once the plan is approved, the agent carries
it through on its own — issue, branch, implementation, tests, pull request — and
squash-merges into `master` when every check is green. It may close a pull
request, its own or Dependabot's, when the approved work makes it redundant.

**Why the approval moves from the diff to the plan.** With one developer, a pull
request waiting for a human merge waits for the one person whose evening it is.
The plan is where a correction is cheap: the wrong approach caught before it is
written costs a sentence, caught in review it costs the work. The developer still
decides what gets built and how; what the agent no longer waits for is a click
confirming checks it can read as well as anyone.

**What makes it safe, and has to stay true.**

- **The ruleset of D40 is unchanged.** Nothing reaches `master` but a squash
  merge of a pull request whose two gates passed on a branch up to date with it.
  The agent merges through the ruleset and never around it: no administrator
  bypass, no change to the ruleset, no disabled or skipped check.
- **The gates only prove what the tests cover, so the agent owns the tests.**
  Every behavior a change adds or alters is covered in the same change
  (§ Tests); where a test is genuinely impossible, the pull request says why. A
  missing check counts as a red one: #42 sat for seven weeks with no run at all,
  and "nothing failed" is not the same as "passed".
- **The diff is held against the plan.** Before merging, the agent re-reads the
  final diff against what was approved. Work that outgrew the plan — a second
  concern, a decision nobody took — goes back to the developer instead of being
  merged.
- **`master` is checked after every merge.** If the merge turned its CI red, the
  agent reverts it at once without asking, since the revert restores the state
  the developer approved, and presents the fix as new work.

**What stays the developer's.** Deploying, because D36 makes shipping a separate
act from merging. Anything outside an approved plan. And the decisions in this
file: an agent writes the entry for a choice the developer made, never for one
it made alone.

**Dependency updates are not an exception to D41.** A Dependabot pull request is
still read before it is merged, never merged automatically. The agent reads it as
the developer would have, and merges it only as part of approved work.

**The condition that would overturn it**: a merged change that passed every gate
and was wrong in a way that reading its diff would have caught. That is the
evidence that a plan is not enough on its own, and the day to put a review of
the diff back before the merge, with a new entry.

## D59 — The server stack, checked again: PostgreSQL 19 now, Django held on 5.2

*2026-12-21*

Revisits the versions of D45, D47 and D16 after four months, against each
project's own release data rather than memory.

**Decision.** Python moves to 3.14.11 and PostgreSQL to 19.0; Django stays on
5.2 LTS; every other dependency moves to the newest version its declared range
allows. uv in CI moves to 0.14.

**What was checked, and what it said.**

| Component  | Was    | Now     | Why not newer                                          |
| ---------- | ------ | ------- | ------------------------------------------------------ |
| Python     | 3.14.7 | 3.14.11 | Django 5.2 does not declare 3.15                       |
| Django     | 5.2.20 | 5.2.20  | 6.1 is not LTS and ends in December 2027; 6.2 LTS is due in April 2027 |
| PostgreSQL | 18.6   | 19.0    | —                                                      |
| mypy       | 2.3.1  | 2.4.1   | both stub packages declare `mypy<2.5`                  |
| uv (CI)    | 0.12.7 | 0.14.0  | —                                                      |

**Why PostgreSQL 19 now, while it is only 19.0.** § Code standards prefers what
others have already run, and a `.0` released a month ago is the opposite of
that. What decides it is that no production database exists yet. Changing major
today costs a development volume and a CI image; changing it once production
holds data costs a `pg_upgrade`, planned downtime and a rollback plan. And the
`.0` risk lands where it is cheapest: by the time step 5 of the roadmap puts a
database on a server, 19 will have had several patch releases, and development
and CI will have been running on it all along. 19 is also supported a year
longer than 18, to November 2031.

**Why Django stays where it is.** D45's reasoning holds unchanged: 6.1 would buy
features at the price of a forced migration again within a year, when 6.2 LTS
arrives. The move to 6.2 is the next time this entry is revisited.

**Why uv had to move.** uv ships its list of downloadable interpreters inside
the binary, so the 0.12 that CI pinned does not know 3.14.11 exists — the trap
`apps/server/AGENTS.md` already records. The two cannot move separately.

**Consequences.**

- Three `type: ignore[type-arg]` in `common/fields.py` are gone: django-stubs
  6.1.3 no longer needs them, and mypy's `warn_unused_ignores` reports them. The
  floor of django-stubs rises to 6.1.3, because the code now depends on it.
- An existing development database has to be recreated: the PostgreSQL 19 image
  refuses to start on a volume holding 18's data, which is a trap recorded in
  `apps/server/AGENTS.md`.
- **What would overturn the PostgreSQL choice:** a defect in 19 that affects
  this application before production exists. Going back to 18 is the same
  recreation of a development volume, and costs as little as this move did.

## D60 — The web toolchain, checked again: Node 26, pnpm held on 11

*2026-12-21*

Revisits the versions D46 and D53 pinned when `apps/web` was scaffolded.

**Decision.** Node moves from 24 to 26. pnpm moves to 11.29.1, the newest of
its line, and not to 12. Every dependency moves to the newest version its range
allows, and eight take a new major: i18next 27, react-i18next 18, msw 3,
vitest 5, @testing-library/jest-dom 8, jsdom 31, vite-plugin-pwa 2 and
@hookform/resolvers 7.

**Why Node 26.** Both 24 and 26 are long-term-support lines, which is what
§ Code standards asks for; the difference is where each one is. 26 became the
active LTS on 2026-10-28 and is supported until April 2029. 24 moved to
maintenance on 2026-10-20 and ends in April 2028. Every engine range in the
tree accepts 26.

**Why not pnpm 12.** Dependabot runs pnpm inside its own updater image, which
bakes in one pnpm 12 release. A project that pins any other pnpm 12 makes every
npm job of Dependabot — version updates and security updates alike — fail
while trying to download its pinned version
(dependabot/dependabot-core#17187, open). Pinning the baked version exactly
would work until Dependabot moves its image, which it does without notice. pnpm
11 is still maintained (11.29.1 is from December 2026), so staying there costs
nothing that a broken updater would not cost more.

**How the majors were checked.** Each one's release notes were read against
where this client uses it, and the whole gate was run on the result:

- **msw 3 renamed `onUnhandledRequest` to `onUnhandledFrame`**, and ignores an
  option it does not know. The suite still passed under the old name, while a
  request with no handler went out to the network with a warning; only `tsc`
  noticed. A test now proves the harness refuses such a request, and fails
  under the old name or under `"warn"`.
- **i18next 27 changed defaults** — `fallbackLng`, `returnEmptyString`,
  strict interpolation types. This client already sets the fallback explicitly,
  has no empty translation and passes the one variable it interpolates.
- **vitest 5 made `toHaveTextContent` strict** for its own matchers. This suite
  uses jest-dom's, which still matches a substring: checked directly, since an
  exact match would have quietly weakened every `not.toHaveTextContent`.
- The breaking changes of @hookform/resolvers 6 and 7 concern the Effect and
  TypeBox resolvers; this client uses zod. vite-plugin-pwa 2 only widens a peer
  range. jsdom 31 needs Node 24.15 or 26.

**And a check that did not exist.** What the service worker precaches is
decided by vite-plugin-pwa and Workbox, and a release that read the
configuration differently would ship a shorter list with a green build. The
application would then stop opening offline, which nobody tries by hand. CI now
reads the list out of the built service worker and requires the shell in it.

**Consequences.**

- The budget moves from 143 to 146 KB, within the 300 of D55.
- pnpm 12 waits for the Dependabot issue to close: an entry in
  `docs/backlog.md` holds the condition.

## D61 — Advisories on transitive JavaScript dependencies are fixed by hand

*2026-12-21*

Refines D41, whose premise holds only part of the time in this ecosystem.

**What was found.** D41 keeps Dependabot's security updates on so that a
vulnerable dependency produces a pull request the moment an advisory exists.
For transitive npm dependencies in this pnpm workspace that held only some of
the time: many of those jobs failed with `dependency_file_not_resolvable`, and
the alerts they were for stayed open. On 2026-12-21, with every pull request
Dependabot had opened merged or closed, 29 alerts were still open, all on
development tooling of `apps/web`. The alerts themselves work, so the gap is
not in noticing but in fixing.

**Decision.** A transitive advisory is fixed by hand, in this order, and
`apps/web/AGENTS.md` carries the procedure:

1. **A fresh resolution of the lock file.** Most fixes lie within a range every
   parent already declares, and pnpm leaves a transitive dependency where it is
   for as long as it still satisfies that range — `pnpm update`, even with
   `--depth Infinity`, and `pnpm audit --fix=update` all left them in place.
   Deleting the lock file and `node_modules` and installing again, together
   with the majors of D60, took 29 alerts to 4.
2. **An advisory that a parent's range blocks, in code this project cannot
   reach,** is dismissed on GitHub as a tolerable risk with that reasoning
   written in the dismissal, and a backlog entry names the release that lifts
   it.
3. **Blocked and reachable:** an override scoped to that parent, with a comment
   and a test of what the parent does with it.

**Why not an override for everything.** `pnpm audit --fix=override` closes every
alert in one command, and that is the problem with it: it forces a version
outside the range a parent declared — here glob 11 to 14 under workbox-build —
into a combination its maintainers never ran, and leaves an entry that nothing
removes when the parent catches up. Where the vulnerable path cannot be reached,
that trade buys a number on a dashboard at the price of a real risk.

**Why not `pnpm audit` as a required check.** It would turn every pull request
red the morning an advisory is published, whatever the change — including the
one fixing it, until it is green — and it depends on a registry endpoint being
up for a merge to happen. The alerts already say what is open; what was missing
was the procedure, not the signal.

**The first application.** The four alerts left after the fresh resolution are
glob and minimatch under workbox-build, which declares `glob ^11.0.1`. workbox
runs them at build time, on this repository's own files and its own patterns:
nothing outside reaches them. They are dismissed as above.

## D62 — An unmet peer range is allowed where a check proves the package works

*2026-12-21*

Amends D53 on its rule, and moves the versions it pinned.

**Decision.** TypeScript moves from 5.9.3 to `~6.0.3`, and ESLint from 9.39.5 to
10. Two peer ranges are now declared unmet on purpose, in `peerDependencyRules`
in `pnpm-workspace.yaml`: `openapi-typescript`'s (TypeScript 5) and
`eslint-plugin-jsx-a11y`'s (ESLint up to 9). D53's rule becomes: **the newest
version with no unmet peer range, unless a check fails when the package stops
working under the newer version** — and that check is named next to the
exception.

**What changed since D53.** ESLint 9 reached end of life on 2026-08-06
(eslint.org/version-support), so the rule as written now held the project on a
linter that receives no fixes. Nothing but `eslint-plugin-jsx-a11y` held it
there, and that plugin has published nothing since October 2024; the pull
requests that add ESLint 10 to its range have been open since February. Waiting
for it has no end date.

**Why D53's worry is answered rather than waived.** D53 refused unmet ranges for
one reason: a linter on a version its plugin does not support does not crash, it
stops reporting, and that looks exactly like a clean file. That is a claim about
behavior, and behavior can be tested. `src/test/eslint.test.ts` lints a fixture
of known accessibility mistakes and requires every rule to report; it was run
against a configuration without the plugin and against an unparsable fixture,
and fails on both. On ESLint 10 the plugin reports exactly what it reports on
9. If a release ever breaks it, the suite says so.

`openapi-typescript` was always the other kind, as D53 already noted: its output
is regenerated and compared on every pull request, and type-checked. With
TypeScript 6.0.3 it produces a byte-identical `schema.d.ts`. Its range had been
narrowing the choice at no cost; with an exception available on the same terms,
it no longer does.

**Why 6.0 and not 7.** `typescript-eslint` declares `typescript <6.1.0`, and
there is nothing to test past it: TypeScript 7 no longer ships the JavaScript
compiler API that both `typescript-eslint` and `openapi-typescript` are built
on, so the range is a fact rather than a lag. 7.1 is stable, and
`typescript-eslint` has an experimental backend that runs it beside 6.0; an
experiment is not what a linter whose silence is the risk should run on. The
tilde in `~6.0.3` is what holds the line, since `latest` on npm is 7 and a caret
would accept a 6.1 that `typescript-eslint` refuses.

**What 6.0 asked of the code.** Two compiler options go: `baseUrl`, which 6.0
reports as deprecated and 7 removes — the `paths` alias works without it — and
`DOM.Iterable`, now part of `DOM`.

**Why the exceptions are declared rather than left as warnings.** An undeclared
unmet range keeps the warning visible and disappears on its own when upstream
widens it. Declared, `pnpm peers check` stays clean, so it keeps meaning what
D53 needs it to mean: anything it reports is new. The price is removing each
exception by hand, which is why both have a backlog entry naming the release
that ends them.

**Consequences.**

- An exception needs a check that fails when the package stops working, not a
  belief that it works. A package whose failure would be silent and cannot be
  tested stays a hard limit, as `typescript-eslint` is.
- TypeScript 7 waits for `typescript-eslint` to accept it and for
  `openapi-typescript` to generate without the compiler API, or for a generator
  that does; the backlog holds both conditions.

## D63 — The manifest's icons are precached with the shell

*2026-12-21*

Amends D29 on what the service worker precaches. Its single cache of API data
stands.

**Decision.** The service worker precaches the icons the web manifest declares,
alongside the shell. `includeManifestIcons: true` is written out in
`vite.config.ts`, and `pnpm run service-worker` requires every icon of the built
manifest in the precache. `favicon.ico` and `apple-touch-icon.png`, which the
manifest does not declare, stay out.

**What was found.** D29 says the service worker precaches "the application
shell and nothing else", and the configuration added that the icons were left
out on purpose: downloading them on whatever connection the install happens
over bought nothing the launcher needs. The built service worker precached them
all the same, with vite-plugin-pwa 1 before the upgrade of D60 as with 2 after
it: the plugin adds the manifest's icons on its own, past `globPatterns`,
through an option that defaults to true. The check of D60 printed the list, and
the two icons were in it.

**Why the behavior is kept rather than the intention.** It is the plugin's
default, and the default is the established option. The cost is small and
bounded: 74 KiB today, downloaded once per install or icon change. In exchange,
anything that later shows an icon without a connection — a notification, a mark
in the interface — finds it. And what D29 guards against is a second cache of
API data disagreeing with TanStack Query; a static file whose revision Workbox
tracks has nothing to disagree with.

**Why not `favicon.ico` and `apple-touch-icon.png` as well.** A browser tab
reads the first, and iOS reads the second when adding to the Home Screen. The
installed application reads neither, so precaching them would download them for
nothing.

**Consequences.**

- The precache is the shell and the manifest's icons. A web font would belong
  there too; API data still does not.
- A change to the icons costs every installed client one download of each, at
  its next update.

## D64 — The shared exercise catalog: changed by its author or staff, with no increments and no machines

*2026-12-21*

**Decision.** Anybody signed in adds an exercise to the catalog; only the
account that added it, or staff, changes it afterwards. The API has no
`DELETE` for an exercise: staff remove one from the admin. An exercise has at
least one primary muscle. It carries no typical increment, and machines are
not modelled.

**Why its author and staff.** The catalog is shared so that one name means one
thing in everybody's charts (`docs/domain-model.md`), and an exercise's load
mode turns every number logged against it into a load, while its muscles
decide where its volume goes (D27). Changing either rewrites the history of
everybody who uses it. Letting anyone change anything would let one person do
that to another; letting only staff would turn every new variant into a
request to whoever runs the instance. The author keeps the correction of their
own mistake, and staff gain nothing they did not have — the admin edits every
row already, the argument D56 makes. An exercise whose author's account is
deleted stays in the catalog, and then only staff can change it. The client
reads `editable` to know whether its user may write; who added an exercise is
not sent.

**Why no `DELETE`.** In a shared catalog, removing an exercise is the operation
that breaks other people's references, and until programs and sessions exist
there are no references to design a rule against. A typo is fixed by renaming;
a duplicate is removed by staff, from the admin.

**Why at least one primary muscle.** An exercise with none would count towards
no muscle group, and every chart of D27 would leave it out without saying so.
It crosses rows, so it cannot be a `CHECK` (D22): the serializer and the
admin's inline both hold it, and say so.

**Why no typical increment.** The domain model put one on the exercise, for
the suggestions to step by. But the step between two sessions is chosen each
time — a kilogram one week, two the next, a kilogram and a half back when the
day calls for it — on equipment that differs from one gym to the next. It is
also already recorded, as the difference between two logged loads. One value
on a shared exercise would be wrong for everybody but its author. How a
suggestion picks a number is decided with the suggestions themselves.

**Why machines are not modelled.** Two machines for one exercise differ in
starting resistance and in the ratio of their levers or pulleys, so the same
number is not the same load on both. A person mostly uses the same machines
for the same exercises, so the error of switching between two of one kind is
sporadic, and it is accepted: the product is meant to be practical and useful
first, and precise where that costs nothing in practicality. A machine loaded
in a different way — plates on each side against a weight stack — has a
different load mode, and becomes a variant with a qualified name, which free
names already allow.

**The condition that would overturn it:** a person who regularly alternates
between machines of one kind for the same exercise, and whose charts become
unreadable for it.

**Consequences.**

- Charts compare a person with themself, on the exercise they logged. Nothing
  compares two people's loads.
- Once sets exist, an author changing an exercise's load mode still rewrites
  the loads of everybody who logged against it. D27 accepts that for a weight,
  as the correction of an attribution; whether it is acceptable for a load
  mode is an open question in `docs/domain-model.md`, to settle with sessions.

## D65 — What is edited online only is created with a `POST`

*2026-12-21*

Turns the test D56 set into a rule, and is the third recorded departure from
§ The API contract's rule about writes.

**Decision.** A resource that D21 leaves out of the write queue — one edited
online only — is created with a `POST` to its collection, and the server
chooses its identifier. It is changed with a `PUT` to its address, with the
preconditions of D24. The exercise catalog is the first; programs and timers,
which D21 names as online-only too, follow the same rule without a decision of
their own.

**Why.** The rule exists because of D21's queue: a client that cannot tell a
request that never arrived from one whose answer was lost retries it, and only
an idempotent write survives that without duplicating a row. D56 named the
question to ask of the next exception — "could a client be replaying this from
a queue?" — and D21 has already answered it for everything edited from a sofa:
no. A `PUT` would need the client to choose the identifier, which D23 allows
for a session alone, for a reason none of these share. Deciding it resource by
resource would write the same decision at every step.

**What a retried `POST` costs.** For an exercise, nothing: its unique name
refuses the second request with `name_taken`. For a resource with no unique
name, a request retried on a failing connection can create a second copy. It
lands in its owner's own list, in plain sight, and is not a wrong number in
anybody's history — the failure D21 actually guards against.

**Consequences.**

- § The API contract in `AGENTS.md` says so, beside the exception for
  authentication.
- What a client may queue — sessions and their sets — stays a `PUT` addressed
  by a natural key, as before.

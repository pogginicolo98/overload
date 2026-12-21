# Overload server — agent guidelines

Rules for `apps/server`, the backend REST API. The repository-wide rules in the
root `AGENTS.md` still apply and are not repeated here; what follows is what is
specific to this application. The reasoning behind each choice is in
`docs/decisions.md` — this file says what to do, that one says why.

## Stack

| What        | Version    | Pinned in                        | Decision |
| ----------- | ---------- | -------------------------------- | -------- |
| Python      | 3.14.11    | `.python-version`                | D47, D59 |
| Django      | 5.2 LTS    | `pyproject.toml`, `uv.lock`      | D45      |
| PostgreSQL  | 19.0       | `compose.yaml`, `server-ci.yml`  | D16, D59 |
| Mailgun     | over SMTP  | `DJANGO_EMAIL_URL` in the env    | D20      |
| psycopg     | 3          | `pyproject.toml`, `uv.lock`      | —        |
| argon2-cffi | current    | `pyproject.toml`, `uv.lock`      | D19, D51 |
| DRF         | 3.18+      | `pyproject.toml`, `uv.lock`      | D45      |
| drf-spectacular | 0.30+  | `pyproject.toml`, `uv.lock`      | D26      |
| uv          | 0.14+      | `server-ci.yml`                  | D59      |

Django is the one dependency with an upper bound in `pyproject.toml`, because
D45 puts this project on the LTS line and 6.x is a feature migration rather
than a security release. Everything else takes a floor and is pinned exactly by
`uv.lock`, so a major version arrives as a pull request somebody reads (D41).

**Check the LTS line when upgrading, do not assume it.** D45 asks for this
explicitly, and D59 records how it was last checked.

## Getting started

```bash
cp .env.example .env
uv run python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
# put that in DJANGO_SECRET_KEY, choose a POSTGRES_PASSWORD, and repeat the
# password inside DATABASE_URL — the container and Django are configured
# separately and neither can see the other's variables
docker compose up -d --wait db
uv sync
uv run manage.py migrate
uv run manage.py createsuperuser
uv run manage.py runserver
```

The application runs on the host and only the database is containerised (D37).

## Commands

| Command                                       | What                                     |
| --------------------------------------------- | ---------------------------------------- |
| `uv sync`                                     | bring the environment to `uv.lock`       |
| `docker compose up -d --wait db`              | start PostgreSQL and wait for it         |
| `docker compose down`                         | stop it, keeping the data                |
| `uv run manage.py runserver`                  | the development server                   |
| `uv run manage.py migrate`                    | apply migrations                         |
| `uv run manage.py makemigrations`             | generate one — then run `ruff format`    |
| `uv run manage.py makemigrations --check --dry-run` | fail if a model changed without one |
| `uv run manage.py check`                      | system checks                            |
| `uv run manage.py check --deploy`             | the same against the production settings |
| `uv run manage.py spectacular --fail-on-warn --file ../../specs/api-v1.yml` | regenerate the committed schema |
| `uv run pytest`                               | the whole suite; needs the database up   |
| `uv run pytest tests/accounts -q`             | one area                                 |
| `uv run ruff check . && uv run ruff format .` | lint and format                          |
| `uv run mypy src tests manage.py`             | type check, `--strict`                   |

**A change is done when all of these are green**, not only the new tests:

```bash
uv run ruff check . && uv run ruff format --check . \
  && uv run mypy src tests manage.py \
  && uv run manage.py makemigrations --check --dry-run \
  && uv run manage.py spectacular --fail-on-warn --file ../../specs/api-v1.yml \
  && git diff --exit-code ../../specs/api-v1.yml \
  && uv run pytest
```

`.github/workflows/server-ci.yml` runs exactly this list against a PostgreSQL of
the same major version, so a pull request cannot merge without it. Running it
here first is not optional politeness: CI tells you thirty seconds later than
your own terminal does, and it tells everyone.

## Layout

```
apps/server/
├── compose.yaml          PostgreSQL for development, nothing else
├── .env.example          every variable the application reads
├── manage.py             defaults to overload.settings.local
├── pyproject.toml        dependencies, ruff, mypy and pytest configuration
├── uv.lock               committed; `uv sync --frozen` builds from it
├── src/overload/         the import package — the only importable copy
│   ├── settings/         base, local, production, and no fourth module
│   ├── urls.py           the admin, and one include per app with endpoints
│   ├── wsgi.py           Gunicorn's entry point (D35)
│   ├── common/           what every app shares: the base model, the lowercase
│   │                     fields, the error envelope, the cache table, the
│   │                     cursor pagination, the correction to the schema
│   ├── accounts/         the user (D19), and the sign-in endpoints
│   └── exercises/        the shared catalog (D64)
└── tests/                mirrors the apps; outside src/ on purpose

specs/api-v1.yml          generated, committed, and compared by CI (D26).
                          At the repository root, not in here: it is the
                          contract between the backend and every client, and
                          apps/web generates its types from it (D30).
```

**Why `src/`.** Without it the package is importable from the working directory,
so the suite can pass against the source tree while the installed package is
broken. The tests live outside it for the same reason: they exercise what will
ship. Adding a `tests/` directory inside `src/overload` would undo that.

**The three remaining apps of D45** — `programs`, `workouts`, `timers` — do not
exist. Each arrives with the first model that needs it.

## Conventions

- **Python names** are PEP 8: modules and functions `snake_case`, classes
  `PascalCase`, constants `UPPER_SNAKE_CASE`. Four-space indentation, 88-column
  lines, both enforced by ruff.
- **Every model inherits `common.models.BaseModel`**, which supplies the UUIDv7
  key, `created_at`, `updated_at` and the `version` that D24's `ETag` is derived
  from. A model with its own primary key needs a reason in `docs/decisions.md`.
- **`version` counts changes to the resource**, not touches to the row. A field
  written by machinery rather than by a person — `last_login` is the first — is
  written with `queryset.update()`, which does not go through `save()` and so
  does not move the `ETag`. Otherwise signing in on a phone makes a profile write
  queued in a browser fail with a `412` over a change nobody can see.
- **Every writable view uses `common.conditional.ConditionalMixin`** (D24). It is
  a mixin on the view rather than checks a handler remembers, because the one
  endpoint where somebody forgot is the one that matters.
- **A handle or an email address is a `LowercaseCharField` or a
  `LowercaseEmailField`** from `common.fields` (D48). Do not lower a value at a
  call site: the field covers every write and every lookup, and a call site is
  somewhere to forget.
- **Every invariant that fits in SQL is a database constraint** (D22), written in
  the same migration as the model, named `<app>_<model>_<what>`, and **with a
  test that bypasses validation and shows the database refusing it**. A
  constraint with no test is a claim. Where an invariant cannot be a constraint,
  say so in the model's docstring rather than letting a reader assume otherwise.
- **Every endpoint is closed unless it says otherwise.** The default
  permission is `IsAuthenticated`, so forgetting to think about authorization
  fails shut rather than open (§ Security). An endpoint that opts out says so on
  the class, where a reviewer sees it.
- **Every error goes through `common.errors`**, which produces the one shape
  § The API contract describes. A view that invents its own body has invented a
  second contract, and a client cannot tell which one it is looking at.
- **Changing an endpoint means regenerating the schema in the same commit**, and
  the web client's types from it: `pnpm run api-types` in `apps/web`. CI
  compares the committed `specs/api-v1.yml` against the code and fails on a
  difference (D26), and the web gate does the same for
  `apps/web/src/api/schema.d.ts` (D30). *Symptom of forgetting the second:* a
  pull request that touched nothing in `apps/web` fails the web gate on
  `git diff --exit-code src/api/schema.d.ts`. A failing check there is not
  noise: it is the contract telling you that you changed it.
- **Every field of a response is required in the schema.** drf-spectacular takes
  "required" from the serializer field, which describes the request; DRF never
  leaves a field out of a response, so `common.schema` marks them all, and a
  field that may be empty is `nullable` instead. Without it a client's types
  would ask it to handle the absence of a field the server always sends.
- **A list is paginated by cursor**, through a subclass of
  `common.pagination.CursorPagination` that sets `ordering` to a unique field —
  on the pagination class, which is where DRF reads it. **Its filters are read
  by name in `get_queryset`** and declared with `extend_schema(parameters=...)`:
  nothing from the query string reaches the ORM unread (§ The API contract).
- **A uniqueness the serializer checks is still a race**, since two requests can
  pass the check together. The write catches the `IntegrityError`, compares the
  constraint's name, and answers with the same code the check would have
  given; any other integrity error is left to raise (`exercises/serializers.py`).
- **Mail is the one place this application owns user-facing words** (D57). A
  template per language under `accounts/templates/emails/`, named
  `<message>.<locale>.subject.txt` and `.body.txt`, chosen by the `locale` on the
  recipient's profile. **A missing template raises rather than falling back to
  English**, and there is a test that one exists for every language the client
  offers. Everything else the API sends is identifiers and values.
- **A new environment variable** is read in `settings/base.py` and documented in
  `.env.example`, in the same change. `DJANGO_*` for a Django setting, standard
  names left standard (`DATABASE_URL`), `OVERLOAD_*` for anything of ours.
- **Nothing that would be wrong in production gets a default.** A missing
  variable stops the application at start-up naming itself.
- **Tests** live in `tests/<app>/test_<subject>.py`, mirroring the application
  they cover. A test is named as a sentence about behaviour —
  `test_a_rest_longer_than_the_bound_is_refused`, not `test_rest_1`. They run
  against the `local` settings; there is deliberately no fourth settings module.
- **Every test carries a docstring**, and ruff enforces it (`D102`, `D103`).
  A docstring rather than a `#` comment because it is the Python convention and
  because pytest, an IDE and `--verbose` all read it, while a comment above the
  `def` is visible to nothing. It says **what the test proves and why that
  matters** — the name already says what it does, so a docstring repeating the
  name is worse than none. One line where one line is enough; a paragraph where
  the reason is the interesting part. The module docstring carries what the
  whole file is about, so no test has to repeat it.
- **Migrations are excluded from lint but not from formatting.** `makemigrations`
  writes code that our rules would reject, and editing generated code by hand is
  worse than not linting it. Run `ruff format` after generating one, so the next
  diff shows what changed rather than a reformat.

## Traps

Each of these cost time once. The symptom is written down as well as the fix,
because the symptom is what you will be looking at.

1. **The app for workout sessions cannot be called `sessions`** (D45). The label
   collides with `django.contrib.sessions` and Django refuses to start with an
   error about something else entirely. It is `workouts`.
2. **PostgreSQL image 18 and later mount at `/var/lib/postgresql`**, not the
   `/var/lib/postgresql/data` every older example shows. *Symptom:* the container
   exits 1 and the log talks about `pg_ctlcluster` and an "unused mount/volume",
   never about the mount being in the wrong place.
3. **`compose.yaml` sets `name: overload`.** Without it the project is named
   after the directory and the container becomes `server-db-1` — a name in
   Docker's shared namespace with no product on it, against § Naming conventions.
4. **`ModelAdmin` is generic to django-stubs but not subscriptable at run time.**
   *Symptom:* `TypeError: type 'UserAdmin' is not subscriptable` at import.
   Write the unparameterised base with `# type: ignore[type-arg]`; every
   `ModelAdmin` here needs that line.
5. **`save(update_fields=[...])` needs widening.** `BaseModel.save` adds
   `version` and `updated_at`, because `auto_now` only fires for a field being
   saved. An override that forgets this loses both, silently.
6. **uv ships its list of downloadable interpreters with the binary**, so an old
   uv installs an old patch release of Python and says nothing. Run
   `uv self update` before trusting `.python-version`.
7. **`uuid.uuid7()` is in the standard library on 3.14.** Do not add a package
   for it (D47).
8. **`.env` has to exist**, or every command fails with `ImproperlyConfigured`
   naming the variable that is missing. That is the intended behaviour.
9. **DRF makes every `APIView` `csrf_exempt`**, and then has
   `SessionAuthentication` enforce CSRF only for a request that is *already*
   authenticated. Signing in is the request that is not. Any view that changes
   something and can be reached unauthenticated needs `csrf_protect` on its
   `dispatch`, or a cross-site POST is accepted. *Symptom:* none. It simply
   works, from anywhere.
10. **DRF answers 403 where 401 belongs.** It downgrades both
   `NotAuthenticated` and `AuthenticationFailed` when no authenticator offers a
   `WWW-Authenticate` header, which a cookie never does. `common.errors` puts
   the 401 back, because a client has to tell "sign in" from "not yours".
11. **`request.data` is a `dict` or a `list`**, depending on what the body
   parsed to. Anything reading a field out of it before a serializer runs — a
   throttle, for instance — has to check, or a JSON array body raises where no
   view can turn it into a 400.
12. **A lookup on a lowercase field lowers its argument**, so
   `filter(username="Alex")` finds `alex` and `filter(username__contains="A")`
   searches for `a`. That is deliberate (D48) and is what makes an exact-match
   sign-in work, but it will surprise anyone expecting a lookup to be inert.
13. **A constraint can make a state unreachable, including in a test.** An
    invitation cannot be stored already expired, because `expires_at > created_at`
    is a `CHECK` — so the test for an expired one waits rather than writing a past
    date or patching a clock. The same constraint caught the first version of
    `register`, which set `consumed_at` on its own and left a row that had been
    used by nobody.
14. **`django.test.client._MonkeyPatchedWSGIResponse` is the type the test client
    returns**, and it exists only in django-stubs. Annotating a helper with the
    public `HttpResponse` types the helper correctly and every caller wrongly,
    because that class has no `json()`. Import the private name under
    `TYPE_CHECKING`; Python 3.14 evaluates annotations lazily, so it is never
    looked up at run time.
15. **ruff and mypy disagree about `http_method_names`.** RUF012 asks for a
    `ClassVar` annotation; Django declares it as an instance variable on `View`,
    so mypy refuses one. mypy wins, because it is reading Django's own types
    rather than applying a general rule — and the suppression is local, with the
    reason beside it. *Symptom:* a fix for one tool breaking the other.
16. **A comment beginning with the word ruff reads as a directive.** Writing
    `# noqa on RUF012, because…` above a line makes ruff report an unused blanket
    `noqa`. Put the word later in the sentence.
17. **A signature is not an expiry, and neither is single use.**
    `django.core.signing` gives you both only if you ask: `max_age` on the load,
    and something in the payload that the operation invalidates. This project ties
    a verification token to the address it names, so completing the verification
    stops it matching. *Symptom:* nothing at all — a replayable token works
    perfectly, which is how a mutation test rather than a review found the
    missing `max_age` check.
18. **Argon2 is slow on purpose**, and the suite pays for it on every user it
   creates. If that ever matters, measure it before weakening the hasher in
   tests — the hasher configuration is part of what the suite proves.
19. **A new PostgreSQL major will not start on the old one's volume.** The image
    finds `/var/lib/postgresql/18/docker` and refuses, rather than starting a
    second cluster beside it. *Symptom:* `docker compose up --wait` reports the
    container exited (1), and the log speaks of `pg_upgrade` and "PostgreSQL
    data in" the old version's directory. For a development database the answer
    is `docker compose down -v` and `migrate` again, which loses its data; keep
    anything worth keeping with `pg_dump` first. A real database gets
    `pg_upgrade`.

## Not here yet, and why

Nothing below is an oversight. Each has a decision behind it and arrives with
the thing that needs it.

- **Per-device token authentication** — D18 enables it when the native client
  exists. The session scheme is here because its client is the next thing built;
  authorization never inspects which credential arrived, so adding the token
  stays additive.
- **Asking for the password again** (D20) — it belongs with the operations that
  need it, which are changing an email or a password. Neither exists yet.
- **Password reset** — D10 says when the need is real, and it is not.
- **WhiteNoise, Gunicorn, the `Dockerfile` and the production compose file** —
  D35, with the deployment. `settings/production.py` holds the hardening that
  belongs to the application itself and nothing about how it is served.
- **The `ETag` and `If-Match` mixin of D24** — it belongs to resource writes,
  and a session is not a resource. It arrives with the first `PUT`.
- **The avatar field** — it needs an upload path and the threat model § Security
  asks for. Adding a field later is an ordinary migration.

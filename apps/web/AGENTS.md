# Overload web — agent guidelines

Rules for `apps/web`, the browser client. The repository-wide rules in the root
`AGENTS.md` still apply and are not repeated here; what follows is specific to
this application. The reasoning behind each choice is in `docs/decisions.md` —
this file says what to do, that one says why.

## Stack

| What        | Version  | Pinned in                          | Decision |
| ----------- | -------- | ---------------------------------- | -------- |
| Node        | 24 LTS   | `.nvmrc`, root `package.json`      | D53      |
| pnpm        | 11.24.0  | root `package.json` `packageManager` | D33    |
| TypeScript  | ^5.9.3   | `package.json`, `pnpm-lock.yaml`   | D53      |
| ESLint      | ^9.39.5  | `package.json`, `pnpm-lock.yaml`   | D53      |
| Vite        | ^8       | `package.json`, `pnpm-lock.yaml`   | D46      |
| React       | ^19      | `package.json`, `pnpm-lock.yaml`   | D46      |
| Tailwind    | ^4       | `package.json`, `pnpm-lock.yaml`   | D28      |
| TanStack Query | ^5    | `package.json`, `pnpm-lock.yaml`   | D29      |
| Vitest, MSW | ^4, ^2   | `package.json`, `pnpm-lock.yaml`   | D46      |

**TypeScript and ESLint are held below their newest majors on purpose** (D53):
`typescript-eslint` caps TypeScript below 6.1, `openapi-typescript` caps it at
5.x, and `eslint-plugin-jsx-a11y` has not declared ESLint 10. The rule that
produced those numbers, and the one to apply when upgrading: **the newest version
with no unmet peer range**, which `pnpm peers check` answers in one command.

**Tailwind 4 is configured in CSS, not in JavaScript.** There is no
`tailwind.config.js`: tokens live in `@theme` in `src/index.css`, and the Vite
integration is `@tailwindcss/vite` rather than a PostCSS plugin. Most examples
online are for 3.

## Getting started

```bash
corepack enable pnpm            # pnpm comes from the packageManager field
pnpm install                    # from the repository root, one lock file (D33)
pnpm --filter web run dev       # or: cd apps/web && pnpm run dev
```

The backend has to be running for anything to work: `cd apps/server` and see its
`AGENTS.md`. Vite proxies `/api` to it (D54), so the browser sees one origin and
the session cookie behaves here exactly as it will in production.

## Commands

Run from `apps/web`.

| Command                | What                                              |
| ---------------------- | ------------------------------------------------- |
| `pnpm run dev`         | the development server, with the API proxy        |
| `pnpm run build`       | type check, then a production build               |
| `pnpm run budget`      | measure the initial load against D32's 200 KB     |
| `pnpm run api-types`   | regenerate `src/api/schema.d.ts` from `specs/`    |
| `uv run tools/icons/generate.py` | regenerate `public/` from the icon master (from the repository root) |
| `pnpm run lint`        | ESLint, including the type-aware and a11y rules   |
| `pnpm run format`      | Prettier, writing                                 |
| `pnpm run types`       | `tsc --noEmit`                                    |
| `pnpm run test`        | Vitest once                                       |
| `pnpm run test:watch`  | Vitest watching                                   |

**A change is done when all of these are green**, not only the new tests:

```bash
pnpm run lint && pnpm run format:check && pnpm run types \
  && pnpm run test && pnpm run build && pnpm run budget
```

`.github/workflows/web-ci.yml` runs exactly that list, plus a check that
`src/api/schema.d.ts` matches the committed schema.

## Layout

```
apps/web/
├── index.html            the only HTML; Vite takes it from here
├── public/               generated icons — see § The icons
├── vite.config.ts        the plugins, the API proxy (D54), Vitest
├── eslint.config.js      flat config; type-aware rules and jsx-a11y
├── scripts/              the bundle budget check (D32)
└── src/
    ├── main.tsx          i18n, the query client, the root
    ├── App.tsx           which of the screens to show
    ├── index.css         Tailwind's entry and the @theme tokens
    ├── api/              schema.d.ts (generated) and the one client (D30)
    ├── auth/             being signed in, as a cached query (D29)
    ├── components/       ui/ holds ours, seeded from shadcn/ui (D28)
    ├── i18n/             the layer and both catalogues (D7)
    ├── lib/              small helpers with no dependencies of their own
    ├── routes/           one file per screen
    └── test/             the harness: MSW, the render helper, setup
```

Tests sit beside what they test, as `*.test.ts` or `*.test.tsx`. That differs
from `apps/server`, where they live outside `src/` for a reason that does not
apply here: there is no installable package to be exercised instead of the
source tree.

## The icons

`assets/app-icon.png` at the repository root is the master, and everything in
`public/` is derived from it by `tools/icons/generate.py`. **Do not edit
`public/` by hand**: a new design is a new master and one command.

Three things that script knows, and that an online generator got wrong when this
set was first produced:

- **The master's corners are black, not transparent.** Whatever made it
  flattened the rounded artwork onto black, which is invisible in a file browser
  and wrong on a home screen: a launcher applies its own mask and the black
  wedges show. Every icon written is filled out to a full square in the
  background colour, which is also what a `maskable` icon has to be.
- **The corner is found by filling inwards from each corner**, not by how dark a
  pixel is. The glyph's brown is *darker* than the anti-aliased edge, so a
  brightness threshold erases the artwork and keeps the corner. That was tried,
  and the icon came out blank.
- **The icons are not precached by the service worker.** They are not the shell:
  the launcher has the icon once the application is installed, and `icon-512.png`
  is 187 KiB. A web font, if one is ever added, would belong there.

The palette lives in the artwork and is sampled rather than typed: cream
`#f9e1c0`, ink `#4e3930`, red `#840122`. `tools/icons/generate.py` prints the
background it found, and `vite.config.ts` carries the two the manifest needs.

## Conventions

- **`src/api/client.ts` is the only thing that talks to the network.** A second
  place would be a second place to forget the CSRF token or the error shape
  (D30). Callers use `unwrap(api.GET(...))`.
- **No user-facing string is written in a component.** Every one goes through
  `t()`, and a new key is added to **both** catalogues in the same change — the
  test in `src/i18n/i18n.test.ts` compares them key by key and fails otherwise.
- **A failure is shown through `errorKeys`**, never `t(\`errors.${code}\`)`
  directly. The server may add a code at any time (§ The API contract) and
  i18next renders a key it does not know as the key itself.
- **The API's `detail` is never shown to anybody.** It is English, for a log.
  The words come from the catalogue, chosen by the `code`.
- **Regenerating the types is part of changing an endpoint**, not a chore CI
  reminds you about: `pnpm run api-types`, in the same commit.
- **Numbers, dates, weights and durations go through `Intl`**, never assembled
  by hand (D7). A training log is full of them.
- **Tap targets are at least 44px** and the layout is mobile-first. This is used
  one-handed, on a phone, between two sets.
- **`@/` means `src/`.** Relative imports beyond one level are not used.
- **Anything added to the initial load is measured.** `pnpm run budget` is not
  advisory: D32 says moving the number is allowed and moving it silently is not.

## Traps

Each of these cost time once, and the symptom is written down as well as the fix
because the symptom is what you will be looking at.

1. **`openapi-fetch` captures `fetch` when the module is imported.** The client
   passes `fetch: (request) => globalThis.fetch(request)` so the lookup is late.
   *Symptom:* every request in the suite fails as `network_error`, as though the
   machine were offline, because MSW replaces `globalThis.fetch` in `beforeAll` —
   which runs after the imports.
2. **MSW under Node needs an absolute URL.** A handler written as `/api/v1/me/`
   matches nothing: there is no document to resolve it against, so the request
   escapes MSW and tries the real network. Use `url("/api/v1/me/")` from
   `src/test/msw.ts`. *Symptom:* `ECONNREFUSED` on the port jsdom serves, and, as
   above, a `network_error` that looks like a real one.
3. **jsdom provides its own `fetch`**, which is not the one MSW patches. This is
   the reason for both of the above, and the reason `globals.fetch` cannot be
   captured anywhere.
4. **`erasableSyntaxOnly` forbids constructor parameter properties.** Write the
   fields out. It is on because it keeps the source runnable by anything that
   only strips types.
5. **`changeOrigin` on the Vite proxy must stay off** (D54). Turning it on
   rewrites the `Host` header, and Django then compares an `Origin` of
   `localhost:5173` against a host of `127.0.0.1:8000`. *Symptom:* every write
   refused as a CSRF failure while reads work.
6. **pnpm 11 gates install scripts through `allowBuilds` in
   `pnpm-workspace.yaml`**, and no longer reads the `pnpm` field in
   `package.json` — it ignores it with one warning. pnpm writes the package into
   that file with a placeholder until somebody answers.
7. **i18next renders a missing key as the key.** See `errorKeys` above.
   *Symptom:* `errors.something` on the screen, which looks like a bug in the
   server.
8. **On signing out, `resetQueries()` refetches and `clear()` takes the
   current-user query with it.** The first discards the `null` just written; the
   second leaves the observer rendering what it last had. Write the `null`, then
   `removeQueries` for everything else. *Symptom:* the interface bounces back to
   the signed-in screen.
9. **The type-aware ESLint rules apply to `eslint.config.js` itself** unless
   `disableTypeChecked` is applied to `**/*.{js,mjs}`. *Symptom:* ESLint refuses
   to start, complaining that a rule needs type information for its own config.
10. **`src/api/schema.d.ts` is the generator's output verbatim**, which is why
    it is in `.prettierignore`. Formatting it makes CI's regenerate-and-diff
    fail, because openapi-typescript indents with four spaces and Prettier with
    two. *Symptom:* a check that reports 189 insertions and 189 deletions with no
    change in content.
11. **`node --version` locally drifts.** Same class as the stale uv in
    `apps/server/AGENTS.md`: patch releases of a runtime, security fixes
    included. `nvm install 24 --latest-npm` before trusting `.nvmrc`.

## Not here yet, and why

- **A router.** React Router is chosen (D46) and arrives with the second address
  worth one. Today the only question is whether anybody is signed in, and a
  route table for that is one row and a redirect.
- **Zustand** (D29) — with the first genuinely client-side state, which is the
  rest timer of D31. Being signed in is server state and belongs to the query
  cache.
- **The persisted query cache, the write queue and `idb-keyval`** (D21, D29).
  They belong to the first screen that writes something worth not losing; a login
  page has nothing to queue.
- **`ETag` and `If-Match` in the client wrapper** (D24) — with the first resource
  write. Nothing the API serves has a version yet.
- **A prompt when a new version is waiting.** `registerType` is `prompt` and
  nothing prompts, which is the conservative half of that pair: a new service
  worker installs, waits, and takes over the next time the application is
  opened. `autoUpdate` can reload the page under somebody, and this is used
  between two sets with a timer running (D31). The prompt arrives when there is
  a reason to interrupt somebody.
- **An Android adaptive icon and a monochrome notification icon.** Both belong to
  `apps/mobile`, and neither can be derived from the master as it stands: an
  adaptive icon needs the glyph alone on transparency, and a notification icon
  needs a silhouette, because Android renders a full-colour one as a white blob.
  Worth exporting from the design source while it still exists rather than
  reconstructing later.
- **Radix beyond the label.** D28 keeps Radix for focus management, keyboard
  handling and escape semantics — a dialog, a menu, a select. A login form has
  none of those, and `class-variance-authority` likewise waits for a component
  with variants to name.

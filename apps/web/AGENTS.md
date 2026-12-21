# Overload web — agent guidelines

Rules for `apps/web`, the browser client. The repository-wide rules in the root
`AGENTS.md` still apply and are not repeated here; what follows is specific to
this application. The reasoning behind each choice is in `docs/decisions.md` —
this file says what to do, that one says why.

## Stack

| What        | Version  | Pinned in                          | Decision |
| ----------- | -------- | ---------------------------------- | -------- |
| Node        | 26 LTS   | `.nvmrc`, root `package.json`      | D60      |
| pnpm        | 11.29.1  | root `package.json` `packageManager` | D33, D60 |
| TypeScript  | ~6.0.3   | `package.json`, `pnpm-lock.yaml`   | D53, D62 |
| ESLint      | ^10      | `package.json`, `pnpm-lock.yaml`   | D53, D62 |
| Vite        | ^8       | `package.json`, `pnpm-lock.yaml`   | D46      |
| React       | ^19      | `package.json`, `pnpm-lock.yaml`   | D46      |
| Tailwind    | ^4       | `package.json`, `pnpm-lock.yaml`   | D28      |
| TanStack Query | ^5    | `package.json`, `pnpm-lock.yaml`   | D29      |
| Vitest, MSW | ^5, ^3   | `package.json`, `pnpm-lock.yaml`   | D46      |

**The rule for TypeScript and ESLint, which publish no LTS line** (D53, D62):
**the newest version with no unmet peer range**, which `pnpm peers check`
answers in one command — **unless a check fails when the package stops
working** under the newer version. Then the range can be declared unmet, in
`peerDependencyRules` in `pnpm-workspace.yaml`, with that check named beside
it. Two are declared today: `openapi-typescript` (TypeScript 5), whose output CI
regenerates and compares, and `eslint-plugin-jsx-a11y` (ESLint 9), which
`src/test/eslint.test.ts` proves still reports. `typescript-eslint` has no
such check and is a hard limit: it stops below TypeScript 6.1, hence the tilde
on `~6.0.3`, since `latest` is already 7.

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
| `pnpm run budget`      | measure the initial load against the ceiling (D55) |
| `pnpm run service-worker` | check the build precaches the offline shell and the icons (D29, D63) |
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
  && pnpm run test && pnpm run build && pnpm run budget \
  && pnpm run service-worker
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
├── scripts/              the bundle budget (D32) and the offline shell (D29)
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
    └── test/             the harness: MSW, the render helper, setup, and the
                          lint check with the mistakes it must catch
```

Tests sit beside what they test, as `*.test.ts` or `*.test.tsx`. That differs
from `apps/server`, where they live outside `src/` for a reason that does not
apply here: there is no installable package to be exercised instead of the
source tree.

## The palette, and the icons

**The palette is written down once**, in `assets/palette.json`:
`background #F5E1C0`, `main #574038`, `accent #86092C`. Every combination in use
clears WCAG AA for normal text — main and accent on the background are 7.5:1 and
7.9:1, the background on main is 7.5:1 — so a new colour is checked before it is
added, and there is a reason not to reach for one.

Three consumers, and none of them repeats the values: `tools/icons/generate.py`
reads that file, so do the manifest colours in `vite.config.ts`, and
`src/index.css` mirrors them as Tailwind tokens because `@theme` is CSS and
cannot read JSON. **`src/palette.test.ts` compares the stylesheet against the
file**, since a one-digit drift between the interface and the application icon is
exactly the kind of difference nobody notices and everybody sees.

Use `bg-background`, `text-main`, `bg-main`, `text-accent`. There is no
`slate-500` in this client and there should not be one: a colour outside the
palette is a design decision, and it goes in `assets/palette.json` with a
contrast check or it does not go in.

**The icons are composed from two files in `assets/`** — `app-icon-glyph.png`,
the mark on transparency, and the palette — by `tools/icons/generate.py`. **Do
not edit `public/` by hand**: a new design is a new glyph and one command.

What that script knows, and what an online generator got wrong when this set was
first produced:

- **Every icon is a full square with no transparency.** That is what `maskable`
  requires — a launcher applies its own mask, and transparency around a
  pre-rounded shape shows as wedges — and what iOS wants, since it renders
  transparency black rather than masking it. The rounding is the platform's to
  apply.
- **The mark is placed by a bounding box that ignores dust.** An exported PNG
  carries pixels at alpha 1 to 7, invisible, spread to the edges of the canvas.
  Pillow's `getbbox()` counts them and reported a box touching two edges for a
  mark that is plainly centred, so anything trimming by it puts the mark in the
  wrong place.
- **Not from the flattened master.** `assets/app-icon.png` is the design as
  delivered and nothing derives from it: its corners are opaque black, because
  whatever produced it flattened the rounded artwork onto black. Composing from
  the glyph instead removed a flood-fill workaround and took `icon-512.png` from
  187 KiB to 62.
- **The manifest's icons are precached by the service worker** (D63), next to
  the shell. vite-plugin-pwa adds them through `includeManifestIcons`, past
  `globPatterns`, so the glob alone does not say what is precached: the built
  list does, and `pnpm run service-worker --verbose` prints it. `favicon.ico`
  and `apple-touch-icon.png` are not in the manifest and are not precached.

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
  advisory. The ceiling is 300 KB (D55) against 146 KB on 2026-12-21, and it fails
  the build: moving the number is allowed, moving it silently is not.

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
    included. `fnm install` or `nvm install`, which both read `.nvmrc`, before
    trusting it.
12. **msw 3 renamed `onUnhandledRequest` to `onUnhandledFrame`, and an option it
    does not know is ignored.** *Symptom:* none in the suite — every test still
    passes, while a request with no handler goes out to the network and only
    warns. `src/test/msw.test.ts` fails if that happens again; `tsc` caught it
    the first time.
13. **Deleting `pnpm-lock.yaml` does not re-resolve anything** while
    `node_modules` exists: pnpm rebuilds the lock file from its own copy in
    `node_modules/.pnpm/lock.yaml` and reports "Already up to date". *Symptom:*
    the advisories a fresh resolution would fix are all still there. Delete
    both `node_modules` directories as well — see § Security advisories.

## Security advisories

Dependabot's alerts work for this client, and its security updates often do
not: for a vulnerable transitive dependency the job fails with
`dependency_file_not_resolvable` and no pull request arrives. An alert still
open after its update was due is fixed by hand (D61).

1. **Inside the ranges first.** Most advisories are fixed by a version every
   parent already accepts, and only a fresh resolution picks it up — an update
   leaves a transitive dependency where it is as long as it still satisfies its
   range:

   ```bash
   rm -rf node_modules apps/web/node_modules pnpm-lock.yaml   # repository root
   pnpm install && pnpm audit
   ```

   Then the whole gate, since every transitive version may have moved.
2. **What is left is blocked by a parent's range.** Read the advisory against
   how the package is used here. If the vulnerable code cannot be reached —
   build-time tooling running on this repository's own files, say — dismiss the
   alert as a tolerable risk, with that reason written in the dismissal, and add
   a `docs/backlog.md` entry naming the parent release that would lift it.
3. **Reachable and blocked:** an `overrides` entry in
   `pnpm-workspace.yaml`, scoped to that parent (`parent>child`), with a comment
   saying which advisory and when it can go — and a test of whatever the parent
   does with it, since that combination is one its maintainers never ran.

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

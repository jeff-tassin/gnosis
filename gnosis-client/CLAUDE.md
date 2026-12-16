# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Build & Development Commands

```bash
yarn dev                    # Start dev server on port 4003 with Vite HMR (override with GNOSIS_CLIENT_PORT)
yarn build                  # Build for production (vite build + tsc type-check)
yarn preview                # Preview production build locally
yarn test                   # Run all tests with Vitest
yarn test path/to/file      # Run a single test file
yarn e2e                    # Build, then run the Playwright browser tests
yarn playwright test e2e/login.spec.ts   # Run one browser test file without rebuilding
```

### Adding UI Components

```bash
pnpm dlx shadcn@latest add <component>   # Add a shadcn component (e.g., button, card)
```

## Architecture Overview

This is the web client for Gnosis — a React 19 + TypeScript frontend built
with TanStack ecosystem tools that talks to the FastAPI `gnosis-server`. See
`../CLAUDE.md` for the product rules.

### Tech Stack
- **Bundler**: Vite with auto code splitting for routes
- **Routing**: TanStack Router (file-based routing)
- **Server State**: TanStack Query for API data and caching
- **Styling**: Tailwind CSS v4 (+ `@tailwindcss/typography` for rendered notes)
- **UI Components**: Shadcn UI (prefer Shadcn components when possible)
- **Markdown**: react-markdown (CommonMark) + rehype-highlight (highlight.js)
- **Testing**: Vitest (unit), Playwright (browser, `e2e/`)

### Source Structure
- `src/routes/` - File-based routing; new `.tsx` files automatically become routes
- `src/routes/__root.tsx` - Root layout: shows the login page or the app shell
- `src/components/layout/` - `AppShell` (nav bar on top; sidebar + viewer below;
  quick switcher), `NavBar` and `Sidebar`
- `src/components/note/` - Note viewer (`NoteView`: edit/live modes, autosave),
  `NoteEditor`, `NoteMarkdown`, `QuickSwitcher`, `NoteList`, dialogs
- `src/components/project/`, `src/components/tag/`, `src/components/auth/`
- `src/hooks/` - TanStack Query hooks; one file per resource (e.g. `useNotes.ts`)
  wrapping the fetch calls and mutations for that resource
- `src/lib/api.ts` - `apiFetch`, the one wrapper around `fetch` for `/api/*`
- `src/lib/noteSaveQueue.ts` - Sends one note's saves one at a time (see Saving
  notes below)
- `src/lib/uiState.ts` - Client-only view state (selected project, sort,
  view mode, tag filter, quick switcher open), persisted to localStorage
- `src/integrations/tanstack-query/` - QueryClient setup
- `src/routeTree.gen.ts` - Auto-generated route tree (do not edit manually)

### Key Patterns
- Root context pattern: `__root.tsx` provides `MyRouterContext` with shared QueryClient
- Data access lives in per-resource hooks under `src/hooks/`. Each hook module
  defines the resource's TypeScript types (mirrors of `api_schemas.py`),
  request functions, and exported `useX` query/mutation hooks. Mutations
  invalidate the relevant query keys in `onSuccess`.
- One `['notes', 'list']` query (summaries of all the user's notes) feeds the
  sidebar, the quick switcher, and wikilink resolution; filtering and sorting
  are pure functions in `components/note/noteFilters.ts`.
- `[[wikilinks]]` and `#tags` are turned into links by the remark plugin in
  `components/note/remarkGnosisLinks.ts`, which works on the parsed markdown
  tree so code is left alone. Its tag pattern mirrors the server's
  `NoteService._TAG_PATTERN` — change both together.
- Saving notes: every save sends `version`, the `NoteResponse.version` the
  text is based on. `NoteView` keeps that as `baseVersion`, taken from the
  note when it is opened and from each save's response. It is not
  `note.version`, which a background refetch can move ahead of the draft.
  - All saves go through `useUpdateNote`, which queues them per note in
    `lib/noteSaveQueue.ts`. A save that names a version this tab has already
    saved over (a rename or the leave-the-note save sent while an autosave is
    in flight) is sent based on the version this tab's last save produced, so
    a tab never conflicts with itself.
  - `isSaveConflict(error)` recognises the server's stale-version 409 by its
    detail text (`STALE_VERSION_DETAIL`, mirrored from the server's
    `routes/notes.py`; the duplicate-title 409 has another text).
  - On a conflict `NoteView` stops saving (autosave, renames, the save on
    leaving) and shows a banner. **Keep mine** loads the server's note and
    saves the draft text over it, keeping the server's title and project.
    **Reload** replaces the draft with the server's note. Saving resumes
    after either.
  - Leaving a note while its conflict is unresolved drops the unsaved edits.
- Logic worth testing goes in a plain `.ts` module with a colocated
  `.test.ts(x)` file.
- File names must differ by more than case (macOS is case-insensitive):
  `NoteList.tsx` and `noteList.ts` would collide.

### Browser tests (Playwright)

`e2e/` holds tests that drive the client and the server together in Chromium.
`yarn e2e` builds the client, then Playwright starts `gnosis-server` on port
7079 and tests the built client that server serves. The server
(`../gnosis-server/src/e2e_server.py`) creates a database for the run in the
test container, starting the container if needed, and drops it at the end. No
Vite dev server is involved, and the app can be running at the same time.

Prerequisites:
- Docker is running.
- Port 7079 is free (in a git worktree, its port slot's port). Playwright never reuses a server that is already on the
  port; it fails instead. For a second run beside the first, set
  `GNOSIS_E2E_SERVER_PORT`.
- Chromium is installed, once: `yarn playwright install chromium`.

Writing tests:
- Import `test` and `expect` from `e2e/fixtures.ts`, not from
  `@playwright/test`.
- The `user` fixture creates a fresh user (starter project "Personal", no
  notes) and removes it, with everything it owns, after the test. Tests never
  depend on seed data or on each other.
- The `loggedInPage` fixture is a page already logged in as that user.
- Users are created by `../gnosis-server/src/e2e_user.py`, which writes to
  the run's database.
- `playwright test` alone tests the last build; rebuild after changing `src/`.
- `E2E_BASE_URL=http://localhost:4003 yarn playwright test` points the tests
  at an app that is already running (a Vite dev server), and Playwright starts
  no server. The server behind that app must use the standing `gnosis` database
  in the test container (`GNOSIS_DB_PORT=2347`), or logins fail: the test users
  exist only there. Start the container yourself (`docker compose up -d --wait`
  in `../gnosis-server`) and apply the migrations to that database
  (`GNOSIS_DB_PORT=2347 GNOSIS_DB_NAME=gnosis PYTHONPATH=src uv run python
  src/migrate.py up`), again after each schema change.
- Reports and traces go to `e2e/report/` and `e2e/test-results/` (gitignored).
  `yarn playwright show-report e2e/report` opens the last report.
- CI runs the suite on pull requests that touch the client or the server
  (`.github/workflows/e2e-ci.yml`). A failed run has a `playwright-report`
  artifact with the report and the traces: unzip it and pass its folder to
  `yarn playwright show-report`.
- Vitest ignores `e2e/` (`test.exclude` in `vite.config.ts`); `yarn build`
  type-checks it.

### TypeScript
- Strict mode enabled with no unused locals/parameters
- Path alias: `@/*` maps to `./src/*`
- Target: ES2022

## Server API Integration

The client connects to the FastAPI `gnosis-server` at `http://localhost:7078`
(in a git worktree, the port comes from its port slot; see `ports.ts` and
Ports in `../CLAUDE.md`).
The server mounts all routes under an `/api` prefix. Vite proxies `/api/*`
requests to the server (stripping the `/api` prefix before forwarding).

### API Reference

See `../gnosis-server/src/routes/` for full endpoint implementations and
`../gnosis-server/src/routes/api_schemas.py` for the request/response schemas.

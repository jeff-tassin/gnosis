# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Status

Gnosis is a personal knowledge manager modeled on [Obsidian](https://obsidian.md): markdown notes that link to each other with `[[wikilinks]]`, organized into projects, tagged with `#tags`, stored in PostgreSQL. It lives in two sibling projects — `gnosis-client/` and `gnosis-server/` (each with its own `CLAUDE.md`). The architecture, tech stack, and conventions are copied from the BJJ app at `/Users/jefftassin/dev/bjj-app`. Ports: client dev server 4003, server 7078, test database 2347 (each can be overridden — see Ports).

## Product Rules

- **Notes** are markdown. Supported: headings, paragraphs, emphasis, unordered lists, links, and fenced code blocks with syntax highlighting. **No images or attachments yet** (image syntax renders nothing).
- **Titles** identify notes and are unique per user, case-insensitively, across all of the user's projects (`idx_notes_user_lower_title`). Titles may not contain `[`, `]`, `|`, or line breaks.
- **Wikilinks**: `[[Title]]` or `[[Title|alias]]`, resolved case-insensitively by title. Following an unresolved link creates the note (in the linking note's project).
- **Projects** group notes; every note belongs to exactly one. The sidebar always shows one project (its dropdown sets it); opening a note switches the sidebar to that note's project. A project that still has notes cannot be deleted.
- **Save versions**: every note has a version that changes on each save. A save states the version it was based on; the server rejects a save based on any other version (409) and leaves the note unchanged, so two tabs or devices cannot silently overwrite each other. Viewing a note does not change its version. After a rejected save the client stops saving that note and shows two choices: **Keep mine** (the browser's text overwrites the server's note) or **Reload** (the unsaved edits are discarded and the server's note is loaded). Saving resumes after the choice.
- **Ownership**: notes, projects, and tags belong to the user who created them. No user can see or learn of another user's data — every query is scoped by `user_id`, and cross-user access answers 404.
- **Tags** follow Obsidian's rules: `#tag` at the start of the text or after whitespace; letters, digits, `_`, `-`, with `/` for nesting (`#inbox/to-read`); at least one non-numeric character; case-insensitive; ignored inside code. They are derived from note text on every save — there is no separate tag editing. Filtering by `inbox` also matches `inbox/to-read`.
- **Todo items**: a line whose first text is `#todo` (leading spaces allowed), then a space and a title, defines a todo item. The tag is exact and case-sensitive (`#TODO` and `#todo/urgent` define none), and code is ignored. `#todo` is also still an ordinary tag. The server stores a note's items on every save, identified by their title within the note: a changed title is a new item. Items always belong to their note's project, and are deleted with their note. Nothing shows them in the app yet. Terms are defined in `GLOSSARY.md`.
- **Quick switcher** (Ctrl/Cmd+O): find a note by title across all projects (fuzzy), search by tag with a leading `#`, or create a note from the typed title.
- **View modes**: *edit* shows the markdown text, *live* shows it rendered (Ctrl/Cmd+E toggles). Text autosaves shortly after typing stops.
- **Sidebar**: notes in case-insensitive alphabetical order or most recently viewed first (`notes.last_viewed_at`).

## Tech Stack

Two sibling projects communicating over REST/JSON:

- **Client**: React 19 + TypeScript (strict, ES2022), Vite, TanStack Router (file-based routes), TanStack Query, Tailwind CSS v4 (config-less, oklch CSS variables), shadcn/ui (new-york style, zinc base), Lucide icons, react-markdown + rehype-highlight, Vitest, Playwright.
- **Server**: Python 3.13, FastAPI + Uvicorn, SQLAlchemy 2.0 (`DeclarativeBase`, `Mapped`/`mapped_column`), Pydantic 2, PostgreSQL via psycopg2, bcrypt for auth, pytest, uv, ruff, basedpyright.

## Commands

Client (from `gnosis-client/`):
- `yarn dev` — Vite dev server with HMR on port 4003
- `yarn build` — `vite build && tsc` (type-check is the lint gate; no separate linter)
- `yarn test` / `yarn test path/to/file` — Vitest
- `yarn e2e` — Playwright browser tests (Chromium). Builds the client, starts a server for the run on port 7079, and tests the built client it serves. It can run while the app is running. Prerequisites: Docker is running, and Chromium is installed once with `yarn playwright install chromium`.

Server (from `gnosis-server/`; `PYTHONPATH=src` is required):
- `PYTHONPATH=src uv run python src/main.py` — run FastAPI/Uvicorn on port 7078
- `PYTHONPATH=src uv run pytest` — integration tests. Docker must be running.
- `PYTHONPATH=src uv run python src/migrate.py <command>` — database migrations: `new <name>`, `up`, `undo`, `status`, `scratch` (see Database)
- `uv run ruff check . && uv run ruff format --check . && uv run basedpyright` — static checks

Every run of pytest or `yarn e2e` creates its own database in the throwaway test container from this checkout's migrations, and drops it at the end. Both start the container if it is not running.

## Ports

The main checkout uses the default ports. A git worktree reserves a **port slot**, a number N from 1 to 20 that adds 10 × N to every default, so worktrees can run the app and the tests at the same time:

| Variable | Default | What it moves |
|---|---|---|
| `GNOSIS_CLIENT_PORT` | 4003 | The Vite dev server. It exits if the port is taken instead of picking another. |
| `GNOSIS_SERVER_PORT` | 7078 | The server, and the target of the client's dev proxy. Set it for both `yarn dev` and the server. |
| `GNOSIS_E2E_SERVER_PORT` | 7079 | The server that `yarn e2e` starts. |
| `GNOSIS_TEST_DB_PORT` | 2347 | The test database's host port, for `docker compose`, pytest, and `yarn e2e`. Set it together with `COMPOSE_PROJECT_NAME`. |
| `COMPOSE_PROJECT_NAME` | `gnosis-test` | The test database's compose project. Slot N uses `gnosis-test-N`, so each worktree has its own container. |

- `scripts/wt` manages worktrees: `new <branch>` creates one in `../gnosis-wt/` with a slot and its dependencies installed, `rm <name>` removes one with its container, scratch database and local branch, and `list` shows them all. See `scripts/wt --help`.
- The slot is recorded in the worktree's untracked `gnosis-server/.env` and is freed when the worktree is removed. The server, pytest, `yarn dev`, `yarn e2e` and `docker compose` read it from there. An environment variable wins over it.
- In a worktree without a slot (made with `git worktree add` or another tool), those commands refuse to run. Run `scripts/wt init` in it first. `docker compose` cannot refuse: there it would replace the main checkout's test container.

The dev database (port 5432, `GNOSIS_DB_PORT`) is shared by every checkout, except worktrees that made a scratch database (see Database).

## Database

PostgreSQL on `localhost:5432` (dev credentials `postgres`/`pass`), database `gnosis`. All tables live in a dedicated **`gnosis` schema** — every SQLAlchemy model sets `__table_args__ = {"schema": "gnosis"}`.

Tables: `gnosis.users`, `gnosis.sessions`, `gnosis.projects`, `gnosis.notes`, `gnosis.tags`, `gnosis.note_tags`, `gnosis.todo_items`.

Conventions:
- The schema is defined by Alembic migrations in `gnosis-server/migrations/versions/`, written in plain SQL and run only through `src/migrate.py`. There is no full schema file. Seed data is separate, in `scripts/seeders.sql`. Reasons: `docs/adr/0001-database-migrations.md`.
- **To change the schema in a worktree:** run `migrate.py scratch` (its server then uses its own seeded database), `migrate.py new <name>`, write the SQL for both directions, and `migrate.py up`. A model change comes with a matching migration. More in `gnosis-server/CLAUDE.md`.
- **The `gnosis` database holds the user's real notes.** It takes only merged migrations: after the PR merges, the user runs `migrate.py up` in the main checkout. It is backed up first. Pass `--unmerged` only when the user says to.
- The server starts only if its database has exactly the checkout's migrations.
- Every table: `created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL`, nullable `updated_at TIMESTAMPTZ` maintained by a per-table `BEFORE UPDATE` trigger calling `gnosis.update_updated_at()`. SQLAlchemy `created_at` uses `server_default=func.now()`.
- Case-insensitive uniqueness (usernames, project names, note titles, tags) is enforced by functional unique indexes on `LOWER(...)`; routes map the violation to a 409 by index name.
- `gnosis.notes.version` is the note's save version: `update_note` checks and increments it in a single `UPDATE ... WHERE version = :base`.
- Model class names: singular table name + `Model` (`note_tags` → `NoteTagModel`), all models in `src/models/gnosis_model.py`. Use `select()`, never `session.query()`. Session parameters are always named `session`.

## Architecture Patterns

**Server** (`gnosis-server/src/`):
- `main.py` — FastAPI app; all routers mounted under `/api`; serves the built client SPA from `../gnosis-client/dist` with an `index.html` catch-all for client-side routes.
- `routes/` — one module per resource; `routes/api_schemas.py` holds all Pydantic models using the `XBase` / `XCreate` / `XUpdate` / `XResponse` pattern with `ConfigDict(from_attributes=True)`.
- Service layer: static-method classes named `XService` (`notes/NoteService.py` — parsing tags and todo items from note text, and syncing both on save).
- `db/connection_manager.py` — singleton engine/sessionmaker exposing a FastAPI `Depends` session generator and a context-manager variant.
- **Auth**: httponly `gnosis_session` cookie holding a random token; `gnosis.sessions` stores its SHA-256 digest. `get_current_user` is injected via the `CurrentUser` annotated alias. Ownership is enforced with `get_owned()`, which returns 404 (never 403) for both missing and other users' rows. There is no sign-up page — users are created with `src/create_user.py`.

**Client** (`gnosis-client/src/`):
- `routes/` — thin file-based route files that mount feature components; `__root.tsx` gates the app behind login and renders the `AppShell` (sidebar + viewer). `routeTree.gen.ts` is generated, never hand-edited.
- `components/<feature>/` — `layout/` (shell, sidebar), `note/` (viewer, editor, markdown renderer, quick switcher, dialogs), `project/`, `tag/`, `auth/`. `components/ui/` holds shadcn primitives.
- `hooks/` — one TanStack Query module per resource containing the resource's TS interfaces (mirrors of `api_schemas.py`, noted with a comment) and query/mutation hooks that invalidate queries in `onSuccess`. Requests go through `lib/api.ts`.
- `lib/uiState.ts` — client-only view state (selected project, sort order, view mode, tag filter), persisted to localStorage.
- Pure logic lives in plain modules with colocated Vitest tests (`noteFilters.ts`, `quickSwitcherMatch.ts`, `remarkGnosisLinks.ts`).
- `e2e/` (beside `src/`) — Playwright tests of the client and server together in a browser. See `gnosis-client/CLAUDE.md`.
- Dev proxy: Vite proxies `/api` → the server, **stripping the `/api` prefix**; in production the server serves the SPA directly.

## Keep in Sync

- The tag syntax is implemented twice: `NoteService._TAG_PATTERN` (server, decides what is stored) and `TOKEN_RE` in `remarkGnosisLinks.ts` (client, decides what is rendered as a tag).
- The text of the stale-save 409, which is how the client tells it from the duplicate-title 409: `STALE_VERSION_DETAIL` in `gnosis-server/src/routes/notes.py` and in `gnosis-client/src/hooks/useNotes.ts`.
- How a checkout finds its ports: `get_port()` in `gnosis-server/src/ports.py` and `getPort()` in `gnosis-client/ports.ts`. The default ports are also in `scripts/wt` (`PORTS`).
- The name format of a test run's database: `_NAME_PATTERN` in `gnosis-server/src/db/throwaway_database.py` and `databaseName()` in `gnosis-client/e2e/server.ts`.
- The test Postgres is defined three times: `gnosis-server/docker-compose.yml` and the `postgres` service in both `.github/workflows/server-ci.yml` and `.github/workflows/e2e-ci.yml`.

## Docs vs. Specs

- **Files in `docs/specs/` describe planned behavior, not current behavior.** Never treat them as a description of the app. Current behavior is documented in the CLAUDE.md files and `docs/design/`.
- A PR that changes behavior updates the current docs in the same PR. The last PR of an epic deletes its spec. See `docs/README.md`.

## Starting an Issue

Each issue is worked on in its own worktree, made with `scripts/wt`. The main checkout stays on `main`.

1. Get the issue's branch name from Linear (`gitBranchName`, such as `jtassin/gno-11-add-scriptswt`). If `scripts/wt list` already shows a worktree for the issue, skip to step 3.
2. Run `scripts/wt new <branch>`. It is done when it prints `Ready.` If only the dependency install failed, the worktree exists: fix the cause and run the failed install in it.
3. Move the session into the worktree: in Claude Code, call `EnterWorktree` with `path` set to the path that `wt` printed. (Its `name` option makes a worktree without a port slot.) Make every edit and run every command there.

After the issue's PR merges, return to the main checkout and run `scripts/wt rm <name>`. If it refuses, report the reason: `--force` discards work, so use it only when the user says to.

## Issue Tracking

Work is tracked in **Linear** (issues are `GNO-<n>`). Beads (`bd`) is no longer used; older commits and branches carry its ids (`gnosis-<id>`).

- Refer to work by its Linear identifier in branch names, commits, and PRs.
- An issue for work described in `docs/specs/` ends its description with a `Spec:` line. A task (an issue with no sub-issues) names the spec and the requirements it covers: `Spec: docs/specs/todos.md: V1, V3-V5`. An epic or feature names the path alone: `Spec: docs/specs/todos.md`. Do not repeat the reference elsewhere in the description.
- `scripts/spec-status [spec]` shows every requirement of a spec with its status and the issues that cover it. It needs `LINEAR_API_KEY`.
- Do not commit or push unless the user asks. At handoff, report the changed files, what was validated, and the suggested next commands.

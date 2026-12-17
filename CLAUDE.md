# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Status

Gnosis is a personal knowledge manager modeled on [Obsidian](https://obsidian.md): markdown notes that link to each other with `[[wikilinks]]`, organized into projects, tagged with `#tags`, stored in PostgreSQL. It lives in two sibling projects — `gnosis-client/` and `gnosis-server/` (each with its own `CLAUDE.md`). The architecture, tech stack, and conventions are copied from the BJJ app at `/Users/jefftassin/dev/bjj-app`. Ports: client dev server 4003, server 7078, PostgreSQL 5432, test PostgreSQL 2345 (see Ports).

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
- `yarn e2e` — Playwright browser tests (Chromium). Builds the client, starts a server for the run on any free port, and tests the built client it serves. It can run while the app is running. Prerequisites: the test server is running, and Chromium is installed once with `yarn playwright install chromium`.

Server (from `gnosis-server/`; `PYTHONPATH=src` is required):
- `PYTHONPATH=src uv run python src/main.py` — run FastAPI/Uvicorn on port 7078
- `PYTHONPATH=src uv run pytest` — integration tests. The test server must be running.
- `PYTHONPATH=src uv run python src/migrate.py <command>` — database migrations: `new <name>`, `up`, `undo`, `status` (see Database)
- `uv run ruff check . && uv run ruff format --check . && uv run basedpyright` — static checks

Tests use the **test server**, a separate PostgreSQL on port 2345, never the app's server. `gnosis-server/README.md` says how to create it. Every run of pytest or `yarn e2e` rebuilds its `gnosis` database from this checkout's migrations and leaves it in place at the end. Run one suite at a time: a second one fails at once while another is running.

## Ports

| Port | Used by | Override |
|---|---|---|
| 4003 | The Vite dev server. It exits if the port is taken instead of picking another. | `GNOSIS_CLIENT_PORT` |
| 7078 | The server, and the target of the client's dev proxy. Set the override for both. | `GNOSIS_SERVER_PORT` |
| 5432 | PostgreSQL, for the app. | `GNOSIS_DB_PORT` |
| 2345 | The test server: PostgreSQL for the tests. | `GNOSIS_TEST_DB_PORT` |

## Database

PostgreSQL on `localhost:5432` (dev credentials `postgres`/`pass`), database `gnosis`. All tables live in a dedicated **`gnosis` schema** — every SQLAlchemy model sets `__table_args__ = {"schema": "gnosis"}`.

Tables: `gnosis.users`, `gnosis.sessions`, `gnosis.projects`, `gnosis.notes`, `gnosis.tags`, `gnosis.note_tags`, `gnosis.todo_items`.

Conventions:
- The schema is defined by Alembic migrations in `gnosis-server/migrations/versions/`, written in plain SQL and run only through `src/migrate.py`. There is no full schema file. Seed data is separate, in `scripts/seeders.sql`. Reasons: `docs/adr/0001-database-migrations.md`.
- **To change the schema:** run `migrate.py new <name>`, write the SQL for both directions, and apply it with `migrate.py up` to a separate database, `gnosis_dev`, never to `gnosis`. Set `GNOSIS_DB_NAME=gnosis_dev` for `migrate.py` and the server; `gnosis-server/README.md` says how to create it. A model change comes with a matching migration. More in `gnosis-server/CLAUDE.md`.
- **The `gnosis` database holds the user's real notes.** It takes only merged migrations: after the PR merges, the user runs `migrate.py up` on `main`. It is backed up first. Pass `--unmerged` only when the user says to. `GNOSIS_ISSUE_MACHINE=1` turns both protections off. It is only for a machine made for one issue, which has no real notes; never set it on the Mac.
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
- The server's default port, 7078: `gnosis-server/src/main.py` and the dev proxy in `gnosis-client/vite.config.ts`.
- The test server (Postgres version, port 2345, marker database `gnosis_test_server`): `gnosis-server/src/db/testing.py`, the `docker run` command in `gnosis-server/README.md`, and the `postgres` service in `.github/workflows/server-ci.yml` and in `.github/workflows/e2e-ci.yml`.

## Docs vs. Specs

- **Files in `docs/specs/` describe planned behavior, not current behavior.** Never treat them as a description of the app. Current behavior is documented in the CLAUDE.md files and `docs/design/`.
- A PR that changes behavior updates the current docs in the same PR. The last PR of an epic deletes its spec. See `docs/README.md`.

## Starting an Issue

Issues are worked on one at a time, each on its own branch in this checkout.

1. Get the issue's branch name from Linear (`gitBranchName`, such as `jtassin/gno-14-server-complete-a-todo-and-archive-it`).
2. Check that the checkout has no uncommitted work. If it has, ask the user what to do with it.
3. Run `git fetch origin`, then create the branch with `git switch --no-track -c <branch> origin/main`. If the branch already exists, switch to it.

After the issue's PR merges, switch back to `main` and pull. Then the user applies any new migrations (see Database).

## Issue Tracking

Work is tracked in **Linear** (issues are `GNO-<n>`). Beads (`bd`) is no longer used; older commits and branches carry its ids (`gnosis-<id>`).

- Refer to work by its Linear identifier in branch names, commits, and PRs.
- An issue for work described in `docs/specs/` ends its description with a `Spec:` line. A task (an issue with no sub-issues) names the spec and the requirements it covers: `Spec: docs/specs/todos.md: V1, V3-V5`. An epic or feature names the path alone: `Spec: docs/specs/todos.md`. Do not repeat the reference elsewhere in the description.
- `scripts/spec-status [spec]` shows every requirement of a spec with its status and the issues that cover it. It needs `LINEAR_API_KEY`.
- Do not commit or push unless the user asks. At handoff, report the changed files, what was validated, and the suggested next commands.

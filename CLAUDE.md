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
- `yarn e2e` — Playwright browser tests (Chromium). Builds the client, starts the server against the test database, and tests the built client it serves. Prerequisites: the test database is up (`docker compose up -d --wait` in `gnosis-server/`), the server port is free (set `GNOSIS_SERVER_PORT` when a dev server is running), and Chromium is installed once with `yarn playwright install chromium`.

Server (from `gnosis-server/`; `PYTHONPATH=src` is required):
- `PYTHONPATH=src uv run python src/main.py` — run FastAPI/Uvicorn on port 7078
- `docker compose up -d --wait && PYTHONPATH=src uv run pytest` — integration tests against the throwaway test database
- `uv run ruff check . && uv run ruff format --check . && uv run basedpyright` — static checks

## Ports

Each port has a default and an environment variable that overrides it, so a second checkout (a git worktree) can run the app and the tests beside the first:

| Variable | Default | What it moves |
|---|---|---|
| `GNOSIS_CLIENT_PORT` | 4003 | The Vite dev server. It exits if the port is taken instead of picking another. |
| `GNOSIS_SERVER_PORT` | 7078 | The server, and the target of the client's dev proxy. Set it for both `yarn dev` and the server. `yarn e2e` starts its own server on it. |
| `GNOSIS_TEST_DB_PORT` | 2347 | The test database's host port, for `docker compose`, pytest, and `yarn e2e`. |
| `COMPOSE_PROJECT_NAME` | `gnosis-test` | The test database's compose project. A checkout with its own name gets its own container, built from its own `scripts/db_schema.sql`. |

The dev database (port 5432, `GNOSIS_DB_PORT`) is shared by every checkout.

## Database

PostgreSQL on `localhost:5432` (dev credentials `postgres`/`pass`), database `gnosis`. All tables live in a dedicated **`gnosis` schema** — every SQLAlchemy model sets `__table_args__ = {"schema": "gnosis"}`.

Tables: `gnosis.users`, `gnosis.sessions`, `gnosis.projects`, `gnosis.notes`, `gnosis.tags`, `gnosis.note_tags`.

Conventions:
- No migration tool. Schema is a hand-maintained DDL file (`gnosis-server/scripts/db_schema.sql`) plus `scripts/seeders.sql`. A model change comes with a matching DDL change.
- Every table: `created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL`, nullable `updated_at TIMESTAMPTZ` maintained by a per-table `BEFORE UPDATE` trigger calling `gnosis.update_updated_at()`. SQLAlchemy `created_at` uses `server_default=func.now()`.
- Case-insensitive uniqueness (usernames, project names, note titles, tags) is enforced by functional unique indexes on `LOWER(...)`; routes map the violation to a 409 by index name.
- `gnosis.notes.version` is the note's save version: `update_note` checks and increments it in a single `UPDATE ... WHERE version = :base`.
- Model class names: singular table name + `Model` (`note_tags` → `NoteTagModel`), all models in `src/models/gnosis_model.py`. Use `select()`, never `session.query()`. Session parameters are always named `session`.

## Architecture Patterns

**Server** (`gnosis-server/src/`):
- `main.py` — FastAPI app; all routers mounted under `/api`; serves the built client SPA from `../gnosis-client/dist` with an `index.html` catch-all for client-side routes.
- `routes/` — one module per resource; `routes/api_schemas.py` holds all Pydantic models using the `XBase` / `XCreate` / `XUpdate` / `XResponse` pattern with `ConfigDict(from_attributes=True)`.
- Service layer: static-method classes named `XService` (`notes/NoteService.py` — tag parsing and the note → tag sync).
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
- `gnosis-server/docker-compose.yml` and the Postgres service in `.github/workflows/server-ci.yml`.

## Docs vs. Specs

- **Files in `docs/specs/` describe planned behavior, not current behavior.** Never treat them as a description of the app. Current behavior is documented in the CLAUDE.md files and `docs/design/`.
- A PR that changes behavior updates the current docs in the same PR. The last PR of an epic deletes its spec. See `docs/README.md`.

## Beads and Specs

- Every bead created for work described in `docs/specs/` sets the spec field: `--spec-id "docs/specs/<file>.md: <requirement labels>"` (for example `--spec-id "docs/specs/todos.md: V1, V2"`). `bd show` prints it as the `Spec:` line.
- An epic sets the path alone.
- Do not repeat the spec reference in the description.
- `bd list --spec "docs/specs/<file>.md"` lists a spec's beads.
- `scripts/spec-status [spec]` shows every requirement of a spec with its status and the beads that cover it.

<!-- BEGIN BEADS INTEGRATION v:1 profile:minimal hash:46cd31e7 -->
## Beads Issue Tracker

This project uses **bd (beads)** for issue tracking. Run `bd prime` to see full workflow context and commands.

### Quick Reference

```bash
bd ready              # Find available work
bd show <id>          # View issue details
bd update <id> --claim  # Claim work
bd close <id>         # Complete work
```

### Rules

- Use `bd` for ALL task tracking — do NOT use TodoWrite, TaskCreate, or markdown TODO lists
- Run `bd prime` for detailed command reference and session close protocol
- Use `bd remember` for persistent knowledge — do NOT use MEMORY.md files

**Architecture in one line:** issues live in a local Dolt DB; sync uses `refs/dolt/data` on your git remote; `.beads/issues.jsonl` is a passive export. See https://github.com/gastownhall/beads/blob/main/docs/core-concepts/sync-concepts.md for details and anti-patterns.

## Agent Context Profiles

The managed Beads block is task-tracking guidance, not permission to override repository, user, or orchestrator instructions.

- **Conservative (default)**: Use `bd` for task tracking. Do not run git commits, git pushes, or Dolt remote sync unless explicitly asked. At handoff, report changed files, validation, and suggested next commands.
- **Minimal**: Keep tool instruction files as pointers to `bd prime`; use the same conservative git policy unless active instructions say otherwise.
- **Team-maintainer**: Only when the repository explicitly opts in, agents may close beads, run quality gates, commit, and push as part of session close. A current "do not commit" or "do not push" instruction still wins.

## Session Completion

This protocol applies when ending a Beads implementation workflow. It is subordinate to explicit user, repository, and orchestrator instructions.

1. **File issues for remaining work** - Create beads for anything that needs follow-up
2. **Run quality gates** (if code changed) - Tests, linters, builds
3. **Update issue status** - Close finished work, update in-progress items
4. **Handle git/sync by active profile**:
   ```bash
   # Conservative/minimal/default: report status and proposed commands; wait for approval.
   git status

   # Team-maintainer opt-in only, unless current instructions forbid it:
   git pull --rebase
   bd dolt push
   git push
   git status
   ```
5. **Hand off** - Summarize changes, validation, issue status, and any blocked sync/commit/push step

**Critical rules:**
- Explicit user or orchestrator instructions override this Beads block.
- Do not commit or push without clear authority from the active profile or the current user request.
- If a required sync or push is blocked, stop and report the exact command and error.
<!-- END BEADS INTEGRATION -->

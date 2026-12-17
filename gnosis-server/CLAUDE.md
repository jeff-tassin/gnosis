# Gnosis Server

## Technology Stack

- **Server Framework**: FastAPI REST Framework
- **Database**: PostgreSQL
- **ORM**: SQLAlchemy

## Database Configuration

- Host: localhost (override with `GNOSIS_DB_HOST`)
- Port: 5432 (override with `GNOSIS_DB_PORT`)
- Username: postgres
- Password: pass
- Database: gnosis (override with `GNOSIS_DB_NAME`). A worktree's scratch database, recorded in its `.env`, comes before this default. `src/db/settings.py` decides.
- Schema: gnosis

### Python

- PYTHONPATH=src

### Migrations (`migrations/versions/`)

The migrations define the schema. `src/migrate.py` is the only way to run them:
there is no `alembic.ini`, because running `alembic` directly would skip the
checks and the backup. `--help` lists its commands.

- Create one with `migrate.py new <name>`; it names the file
  `<UTC timestamp>_<name>.py`. Write plain SQL in `op.execute()`. Index common
  query columns.
- `downgrade()` reverses `upgrade()`. If it cannot, it raises `IrreversibleError`
  with the reason. A test runs every migration up, down and up again.
- A migration may change data too. It never imports the app's models, because
  they change and the migration must not.
- A merged migration is never edited. Fix it with a new one. While yours is
  unmerged, edit it freely and run `migrate.py scratch --reset`.
- The history is a single line. If another migration merged first, set your
  `down_revision` to it. Tests and `migrate.py` fail on a fork.
- All pending migrations run in one transaction, so a failed `up` changes
  nothing. Statements that cannot run in a transaction
  (`CREATE INDEX CONCURRENTLY`) do not work.
- `up` and `undo` on `gnosis` run only from the main checkout, on `main`, with
  every migration on `origin/main`. They first back it up to `~/.gnosis/backups`
  (`src/db/backup.py`).
- `src/db/migrations.py` is the library behind it. `require_current()` is what
  stops the server from starting on a database that is behind or ahead.

### Data Model (`@src/models/`)

- SQLAlchemy 2.0+ ORM models using `DeclarativeBase`
- Every table has an auto-incrementing primary key, defined as:
  `id INT4 GENERATED ALWAYS AS IDENTITY PRIMARY KEY`
- Exception: a table that defines constants has a non-auto-incrementing
  primary key, defined as `id INT4 PRIMARY KEY`. Its ids are assigned by hand
  in the migration.
- All tables should have a created_at and updated_at timestampz column.
- The created_at column should be defined as: `TIMESTAMPTZ DEFAULT NOW() NOT NULL`
- The updated_at column should be defined as: `TIMESTAMPTZ`
- The updated_at column is managed by the following trigger function:
  ```sql
  CREATE OR REPLACE FUNCTION gnosis.update_updated_at()
  RETURNS TRIGGER AS $$
  BEGIN
      NEW.updated_at = NOW();
      RETURN NEW;
  END;
  $$ LANGUAGE plpgsql;
  ```
- When creating a table, add a trigger to call this function on UPDATE:
  ```sql
  CREATE TRIGGER <table_name>_updated_at
      BEFORE UPDATE ON <table_name>
      FOR EACH ROW
      EXECUTE FUNCTION gnosis.update_updated_at();
  ```
- Exception: the `notes_updated_at` trigger has a `WHEN` clause so that
  recording a view (`last_viewed_at`) does not bump `updated_at`.

### SQLAlchemy
- SQLAlchemy models should be stored in the module @src/models/gnosis_model.py
- A test (`src/db/migrations_integration_test.py`) fails when the models' tables, columns or keys differ from the migrated schema.
- All SQLAlchemy queries should use select statements instead of calling session.query().
- All created_at columns in SQLAlchemy should have server_default=func.now()
- SQLAlchemy model class names should be the singular form of the table name concatenated with "Model" (e.g., table `note_tags` → `NoteTagModel`).
- When a SQLAlchemy session is a function parameter, the parameter name should be `session`. This includes sessions injected with `Depends()` in FastAPI routes.

### Dataclasses

- Dataclass names should end with `Data` (e.g., a dataclass for a person's street address → `AddressData`).

## Constraints

- Use ISO 8601 for all date fields

## Ownership

- Every user-data table has a `user_id`; every query is scoped by it.
- Load a single row with `get_owned()` (`@src/auth/auth_utils.py`), which
  answers 404 — never 403 — for both missing rows and other users' rows.
- Ids in request bodies (e.g. a note's `project_id`) are checked with
  `get_owned()` too.

## Note Versions

- `gnosis.notes.version` (INT4, starts at 1) is incremented on every save
  (`PUT /notes/{id}`), even one that changes nothing. Recording a view leaves
  it alone.
- `NoteResponse.version` returns it; `NoteUpdate.version` is required and names
  the version the save is based on. A missing version answers 422.
- `update_note` checks and increments in one statement
  (`UPDATE ... WHERE id = :id AND version = :base ... RETURNING id`), so of two
  saves from the same version exactly one succeeds. The other answers 409 with
  `STALE_VERSION_DETAIL` and changes nothing. The duplicate-title 409 has a
  different detail text.
- Any other code that changes a note's title, text or project must increment
  the version in the same way.

## Todo Items

- `NoteService.sync_todo_items` brings a note's `gnosis.todo_items` rows up to
  date with its text and project. `create_note` and `update_note` call it in the
  transaction of the save; any other code that changes a note's text or project
  must too.
- Rows are matched to `#todo` lines by exact title, equal titles in order of
  appearance. A matched row keeps its id, `created_at` and `position`; only its
  `line_number` is refreshed.
- `position` (FLOAT8) is the place in the project's manual order, lowest first.
  New items, and items whose note moved to another project, go to the end
  (highest + 1). Values are not consecutive: to move one item, give it a
  position between its new neighbors'.
- Code that assigns positions first locks the project row
  (`NoteService.lock_manual_order`), so simultaneous saves and moves do not pick
  the same ones.
- `GET /todo-items?project_id=` lists a project's items in manual order
  (`position`, then `id`), each with its note's title. Another user's project
  answers 404.
- `POST /todo-items/{id}/move` with `{"after_id": <id> | null}` places the item
  directly after another item of its project, or first. The server finds the
  next neighbor itself and gives the item a position between the two, so a move
  writes one row. When no float is left between them, the project is renumbered
  1, 2, 3…, writing only rows whose position changes. It answers the project's
  new list. Another user's item, as either id, answers 404; an `after_id` in
  another project, or the item itself, answers 422.
- Notes saved before the table existed have no rows until their next save.

## API Layer

- Use FastAPI REST Framework to expose REST endpoints
- Route modules go into the routes directory
- Store API schema definitions in @src/routes/api_schemas.py

## Running

- `PYTHONPATH=src uv run python src/main.py` — run FastAPI/Uvicorn on port 7078. In a git worktree the port comes from its port slot (`src/ports.py`; see Ports in `../CLAUDE.md`). `GNOSIS_SERVER_PORT` overrides both.
- Serves the built SPA from the sibling `../gnosis-client/dist` directory in production.
- `PYTHONPATH=src uv run python src/create_user.py <username>` — create a user (there is no sign-up page).
- `src/e2e_server.py` is the server for the client's browser tests (`gnosis-client/e2e`). Playwright starts it; it creates the run's database and drops it when stopped. `src/e2e_user.py` creates and removes the tests' users in that database.

## Type Checking

- `uv run basedpyright` — type-checks `src/`, `migrations/` and `conftest.py` in `standard` mode, ignoring `*_integration_test.py` files (configured under `[tool.basedpyright]` in `pyproject.toml`); also runs in the Server CI lint job.
- The codebase is clean: there is no baseline file, so any reported error is a new one and fails CI.

## Pytest
- All integration test file names should end with _integration_test.py
- All integration tests for a module should reside in the same folder as the module they are testing
- Every run creates its own database in the test container (`docker-compose.yml`, port 2347) from the checkout's migrations and `seeders.sql`, and drops it at the end. It never uses the dev database. `conftest.py` does this through `src/db/throwaway_database.py`, which also starts the container if it is not running and drops databases over a day old that killed runs left behind.
- `GNOSIS_DB_PORT` has no effect on tests. A git worktree uses its own container, from its port slot. To choose another by hand, set `GNOSIS_TEST_DB_PORT` and `COMPOSE_PROJECT_NAME` together.
- Shared test helpers live in `src/routes/test_helpers.py`. Tests create uniquely named data and clean up after themselves.

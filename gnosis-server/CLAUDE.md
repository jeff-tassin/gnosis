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
- Database: gnosis
- Schema: gnosis

### Python

- PYTHONPATH=src

### Database Schema (`@scripts/db_schema.sql`)

PostgreSQL DDL with indexes on common query columns.

### Data Model (`@src/models/`)

- SQLAlchemy 2.0+ ORM models using `DeclarativeBase`
- Every table has an auto-incrementing primary key, defined as:
  `id INT4 GENERATED ALWAYS AS IDENTITY PRIMARY KEY`
- Exception: a table that defines constants has a non-auto-incrementing
  primary key, defined as `id INT4 PRIMARY KEY`. Its ids are assigned by hand
  in the DDL.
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
- When creating DDL for a table, add a trigger to call this function on UPDATE:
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

## API Layer

- Use FastAPI REST Framework to expose REST endpoints
- Route modules go into the routes directory
- Store API schema definitions in @src/routes/api_schemas.py

## Running

- `PYTHONPATH=src uv run python src/main.py` — run FastAPI/Uvicorn on port 7078
- Serves the built SPA from the sibling `../gnosis-client/dist` directory in production.
- `PYTHONPATH=src uv run python src/create_user.py <username>` — create a user (there is no sign-up page).

## Type Checking

- `uv run basedpyright` — type-checks `src/` and `conftest.py` in `standard` mode, ignoring `*_integration_test.py` files (configured under `[tool.basedpyright]` in `pyproject.toml`); also runs in the Server CI lint job.
- The codebase is clean: there is no baseline file, so any reported error is a new one and fails CI.

## Pytest
- All integration test file names should end with _integration_test.py
- All integration tests for a module should reside in the same folder as the module they are testing
- Tests run against the throwaway test database from `docker-compose.yml` on port 2347, not the dev database: `conftest.py` defaults `GNOSIS_DB_PORT` to 2347. Start it with `docker compose up -d --wait` before running pytest.
- Shared test helpers live in `src/routes/test_helpers.py`. Tests create uniquely named data and clean up after themselves.

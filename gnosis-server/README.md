# Gnosis Server

REST server for Gnosis, a markdown knowledge manager. See `../CLAUDE.md` for
the product rules and architecture.

## Setting up the dev database

The server expects a `gnosis` database with a `gnosis` schema on
`localhost:5432` (user `postgres`, password `pass`). Run these from
`gnosis-server/`.

```bash
PGPASSWORD=pass psql -h localhost -U postgres -c "CREATE DATABASE gnosis"
```

```bash
PGPASSWORD=pass psql -h localhost -U postgres -d gnosis -v ON_ERROR_STOP=1 -c "CREATE SCHEMA gnosis" -f scripts/db_schema.sql -f scripts/seeders.sql
```

The seed data creates the user `jeff` (password `pass`) with one project.
Add further users with:

```bash
PYTHONPATH=src uv run python src/create_user.py <username>
```

## Running

```bash
PYTHONPATH=src uv run python src/main.py
```

The API is served on port **7078** under `/api`. If `../gnosis-client` has
been built (`yarn build`), the server also serves the web app at `/`.

## Static Linting

```bash
uv run ruff check . && uv run ruff format --check . && uv run basedpyright
```

## Running the tests against the test database

`docker-compose.yml` starts a throwaway Postgres 16 for the test suite, so
tests don't touch the dev database. It listens on port **2347** (the dev
database stays on 5432). Requires Docker.

Start the database. `--wait` returns once the schema and seed data have
loaded:

```bash
docker compose up -d --wait
```

Run the tests. `conftest.py` sets `GNOSIS_DB_PORT=2347` automatically, so
pytest always uses the test database:

```bash
PYTHONPATH=src uv run pytest
```

Stop the database and discard its data:

```bash
docker compose down
```

### Notes

- **Fresh every time.** The data lives in memory. Each `up` after a `down`
  rebuilds the database from `scripts/db_schema.sql` and
  `scripts/seeders.sql`, so run `down` then `up` to pick up a schema change.
- **The test database must be running.** If it isn't, pytest fails with
  "Cannot connect to the database at localhost:2347".
- **Using another database.** An explicit `GNOSIS_DB_PORT` overrides the
  default.
- **CI.** `.github/workflows/server-ci.yml` defines an equivalent Postgres
  service of its own; keep the two in sync when changing either.

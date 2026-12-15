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

The tests run in a throwaway Postgres 16 container (`docker-compose.yml`), so
they don't touch the dev database. It listens on port **2347** (the dev
database stays on 5432). Requires Docker.

```bash
PYTHONPATH=src uv run pytest
```

pytest starts the container if it isn't running, and leaves it running. To
stop it and discard its data:

```bash
docker compose down
```

### Notes

- **Fresh every run.** Each run creates its own database from
  `scripts/db_schema.sql` and `scripts/seeders.sql` and drops it at the end. A
  schema change needs no extra step, and runs can overlap.
- **Killed runs.** A run that is killed leaves its database behind. Later runs
  drop such databases once they are a day old.
- **Git worktrees.** Each uses its own container and port, reserved by
  `scripts/wt`.
- **Another port.** Set `GNOSIS_TEST_DB_PORT` and `COMPOSE_PROJECT_NAME`
  together. `GNOSIS_DB_PORT` is the app's database and has no effect on tests.
- **CI.** `.github/workflows/server-ci.yml` defines an equivalent Postgres
  service of its own; keep the two in sync when changing either.

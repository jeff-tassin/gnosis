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
PYTHONPATH=src uv run python src/migrate.py up
```

```bash
PGPASSWORD=pass psql -h localhost -U postgres -d gnosis -v ON_ERROR_STOP=1 -f scripts/seeders.sql
```

The seed data creates the user `jeff` (password `pass`) with one project.
Add further users with:

```bash
PYTHONPATH=src uv run python src/create_user.py <username>
```

## Migrations

The schema is changed with migrations, in `migrations/versions/`.

```bash
PYTHONPATH=src uv run python src/migrate.py <command>
```

| Command | What it does |
|---|---|
| `new <name>` | Creates an empty migration to fill in |
| `up` | Applies every pending migration |
| `undo` | Reverts the latest one |
| `status` | Lists them and shows which are applied |
| `scratch` | Gives a git worktree its own database with seed data. `--reset` rebuilds it, `--drop` removes it |
| `adopt` | Starts the history of a database built from the old `db_schema.sql`. Needed once |

The server does not start while migrations are pending, or if the database has
one that the checkout does not.

The `gnosis` database takes only merged migrations: `up` and `undo` change it
only from the main checkout, on `main`. `--unmerged` overrides that.

### Backups

`up` and `undo` first back up `gnosis` to `~/.gnosis/backups/` and keep the
latest 10. This needs a `pg_dump` at least as new as the server
(`brew install libpq`; it is found there without being on the `PATH`). The files
contain every note, so only you can read them.

To restore one, stop the server and load it into a new database:

```bash
PGPASSWORD=pass psql -h localhost -U postgres -c "CREATE DATABASE gnosis_restored TEMPLATE template0"
PGPASSWORD=pass $(brew --prefix libpq)/bin/pg_restore -h localhost -U postgres -d gnosis_restored ~/.gnosis/backups/<file>
```

A `pg_restore` newer than the server may report one ignored error about
`transaction_timeout`. It is harmless. Check the result by starting the server
with `GNOSIS_DB_NAME=gnosis_restored`, then swap the names with
`ALTER DATABASE ... RENAME TO ...`.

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

- **Fresh every run.** Each run creates its own database from the
  migrations and `scripts/seeders.sql` and drops it at the end. A
  schema change needs no extra step, and runs can overlap.
- **Killed runs.** A run that is killed leaves its database behind. Later runs
  drop such databases once they are a day old.
- **Git worktrees.** Each uses its own container and port, reserved by
  `scripts/wt`.
- **Another port.** Set `GNOSIS_TEST_DB_PORT` and `COMPOSE_PROJECT_NAME`
  together. `GNOSIS_DB_PORT` is the app's database and has no effect on tests.
- **CI.** `.github/workflows/server-ci.yml` and `e2e-ci.yml` each define an
  equivalent Postgres service of their own; keep all three in sync.

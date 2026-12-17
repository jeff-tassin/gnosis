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
| `adopt` | Starts the history of a database built from the old `db_schema.sql`. Needed once |

The server does not start while migrations are pending, or if the database has
one that the checkout does not.

The `gnosis` database takes only merged migrations: `up` and `undo` change it
only when `main` is checked out. `--unmerged` overrides that. On a machine made for one
issue, `GNOSIS_ISSUE_MACHINE=1` turns off this check and the backup. Never set it
where `gnosis` holds real notes.

### Trying a migration

Use a separate database, `gnosis_dev`. Create it once:

```bash
PGPASSWORD=pass psql -h localhost -U postgres -c "CREATE DATABASE gnosis_dev TEMPLATE template0"
GNOSIS_DB_NAME=gnosis_dev PYTHONPATH=src uv run python src/migrate.py up
PGPASSWORD=pass psql -h localhost -U postgres -d gnosis_dev -v ON_ERROR_STOP=1 -f scripts/seeders.sql
```

Set `GNOSIS_DB_NAME=gnosis_dev` for every later `migrate.py` command and for the
server. To start over, run `DROP DATABASE gnosis_dev` and create it again.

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

## Running the tests

The tests need the **test server**: a PostgreSQL of their own on port 2345, so
that they never touch the one with the app's database. Create it once:

```bash
docker run -d --name gnosis-test-db --restart unless-stopped \
  -e POSTGRES_PASSWORD=pass -e POSTGRES_DB=gnosis_test_server \
  -p 127.0.0.1:2345:5432 --tmpfs /var/lib/postgresql/data postgres:16
```

Then:

```bash
PYTHONPATH=src uv run pytest
```

### Notes

- **Fresh every run.** Each run drops the server's `gnosis` database and rebuilds
  it from the migrations and `scripts/seeders.sql`, so a schema change needs no
  extra step. It stays after the run, for a look at what a failed test left.
- **One run at a time.** pytest and `yarn e2e` share that database. A run that
  starts during another one fails at once.
- **The marker.** Tests refuse a server that has no database named
  `gnosis_test_server`. Never create it on a server that holds notes: the tests
  would then drop `gnosis` there.
- **Nothing is kept.** The data is in memory, so restarting the container empties
  it.
- **Another server.** `GNOSIS_TEST_DB_PORT` changes the tests' port.
  `GNOSIS_DB_PORT` applies only to the app, and `GNOSIS_DB_HOST` to both.
- **CI.** `.github/workflows/server-ci.yml` and `e2e-ci.yml` each define the same
  Postgres service; keep them in sync.

# Migrations are the schema's source of truth, and `gnosis` takes only merged ones

The schema used to be one hand-maintained DDL file, `db_schema.sql`, and changes
were applied to the dev database by hand. That database is shared by every
worktree and holds real notes. We now use Alembic, and dev, scratch and test
databases are all built by running the migrations, so every test run exercises
them.

- **No full schema file.** Keeping one beside the migrations would mean writing
  each change twice. The cost is that no single file shows the whole schema.
- **Plain SQL, not Alembic operations or autogenerate.** The schema relies on
  triggers and `LOWER(...)` indexes, which the models do not declare and
  autogenerate would miss. A test compares the models' tables, columns and keys
  with the migrated schema.
- **`gnosis` takes only migrations that are on `origin/main`**, applied by
  command and after a backup. Applying them when the server starts was rejected:
  starting an unmerged branch would change the database under every other
  checkout. A branch uses a scratch database instead.
- **A single line of history.** Alembic can merge forked histories, but then the
  order depends on the database. The second branch to merge re-points its
  migration instead.

"""Alembic's entry point, run by src/db/migrations.py for every command.

There is no alembic.ini: running `alembic` directly would skip the checks and the
backup in src/migrate.py.
"""

from alembic import context
from sqlalchemy import text

from db.migrations import VERSION_TABLE_SCHEMA

connection = context.config.attributes["connection"]

context.configure(connection=connection, version_table_schema=VERSION_TABLE_SCHEMA)

with context.begin_transaction():
    # Two runs at once would both apply the same migration. The second waits
    # here, then finds nothing to do. The number is arbitrary.
    connection.execute(text("SELECT pg_advisory_xact_lock(7078)"))
    # The table that records the applied migration lives in this schema.
    connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {VERSION_TABLE_SCHEMA}"))
    context.run_migrations()

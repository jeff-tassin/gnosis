"""Applies and inspects the migrations in gnosis-server/migrations/versions.

Alembic does the work. Callers pass a connection and own its transaction, so a
run that fails partway changes nothing. src/migrate.py is the command line.
"""

import io
from dataclasses import dataclass
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import Script, ScriptDirectory
from sqlalchemy import Connection, text

_SERVER_ROOT = Path(__file__).resolve().parents[2]
VERSIONS_DIR = _SERVER_ROOT / "migrations" / "versions"
VERSION_TABLE_SCHEMA = "gnosis"
COMMAND = "PYTHONPATH=src uv run python src/migrate.py"


class MigrationError(Exception):
    """A problem to report without a traceback."""


class IrreversibleError(MigrationError):
    """Raised by the downgrade() of a migration that cannot be undone."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"This migration cannot be undone: {reason}.")


@dataclass
class State:
    """Where a database is in the migration history."""

    applied: str | None
    has_tables: bool
    # Oldest first. Empty when the database is ahead of this checkout.
    pending: list[Script]
    # The applied migration is not in this checkout.
    is_ahead: bool


def config(connection: Connection | None = None) -> Config:
    result = Config(stdout=io.StringIO())
    # Alembic reads % as interpolation, so a literal one is doubled.
    for option, value in {
        "script_location": str(_SERVER_ROOT / "migrations"),
        "version_locations": str(VERSIONS_DIR),
        "path_separator": "newline",
        "file_template": "%(rev)s_%(slug)s",
    }.items():
        result.set_main_option(option, value.replace("%", "%%"))
    result.attributes["connection"] = connection
    return result


def history() -> list[Script]:
    """Every migration in this checkout, oldest first."""
    scripts = ScriptDirectory.from_config(config())
    heads = scripts.get_heads()
    if len(heads) > 1:
        raise MigrationError(
            f"More than one migration is the latest: {', '.join(sorted(heads))}."
            " Set the down_revision of the one that is not on main yet to the"
            " other, so that they form a single line."
        )
    return list(reversed(list(scripts.walk_revisions())))


def get_state(connection: Connection) -> State:
    applied = MigrationContext.configure(
        connection, opts={"version_table_schema": VERSION_TABLE_SCHEMA}
    ).get_current_revision()
    has_tables = bool(
        connection.scalar(
            text(
                "SELECT EXISTS (SELECT 1 FROM pg_tables WHERE schemaname = 'gnosis'"
                " AND tablename <> 'alembic_version')"
            )
        )
    )
    migrations = history()
    ids = [migration.revision for migration in migrations]
    if applied is None:
        return State(None, has_tables, migrations, is_ahead=False)
    if applied not in ids:
        return State(applied, has_tables, [], is_ahead=True)
    return State(
        applied, has_tables, migrations[ids.index(applied) + 1 :], is_ahead=False
    )


def require_usable(state: State) -> None:
    """Fail unless migrations can be applied to, or undone from, this state."""
    if state.is_ahead:
        raise MigrationError(
            f"The database has migration {state.applied}, which this checkout does"
            " not have. Update the checkout (merge or rebase onto main)."
        )
    if state.applied is None and state.has_tables:
        raise MigrationError(
            "The database has tables but no migration history. If it was built"
            f" from the old db_schema.sql, run `{COMMAND} adopt` once."
        )


def require_current(connection: Connection) -> None:
    """Fail unless the database has exactly this checkout's migrations."""
    state = get_state(connection)
    require_usable(state)
    if state.pending:
        names = ", ".join(migration.revision for migration in state.pending)
        raise MigrationError(
            f"The database is missing migrations: {names}. Run `{COMMAND} up`."
        )


def upgrade(connection: Connection, revision: str = "head") -> None:
    command.upgrade(config(connection), revision)


def undo_latest(connection: Connection) -> None:
    state = get_state(connection)
    require_usable(state)
    if state.applied is None:
        raise MigrationError("No migration has been applied.")
    latest = next(m for m in history() if m.revision == state.applied)
    command.downgrade(config(connection), str(latest.down_revision or "base"))


def mark_applied(connection: Connection, revision: str) -> None:
    """Record a migration as applied without running it."""
    command.stamp(config(connection), revision)


def seed(connection: Connection) -> None:
    sql = (_SERVER_ROOT / "scripts" / "seeders.sql").read_text()
    # Not text(): the SQL is sent as it is, so a colon is only a colon.
    connection.exec_driver_sql(sql)


def describe_schema(connection: Connection) -> set[str]:
    """Everything in the gnosis schema as text, to compare two databases.

    Leaves out the migration history and the order of columns.
    """
    queries = [
        """
        SELECT concat_ws(' ', 'column', c.relname || '.' || a.attname,
                         format_type(a.atttypid, a.atttypmod),
                         CASE WHEN a.attnotnull THEN 'not null' END,
                         CASE WHEN a.attidentity <> '' THEN 'identity ' || a.attidentity::text END,
                         'default ' || pg_get_expr(d.adbin, d.adrelid))
        FROM pg_attribute a
        JOIN pg_class c ON c.oid = a.attrelid
        LEFT JOIN pg_attrdef d ON d.adrelid = c.oid AND d.adnum = a.attnum
        WHERE c.relnamespace = 'gnosis'::regnamespace AND c.relkind IN ('r', 'p', 'v', 'm')
          AND a.attnum > 0 AND NOT a.attisdropped AND c.relname <> 'alembic_version'
        """,
        """
        SELECT indexdef FROM pg_indexes
        WHERE schemaname = 'gnosis' AND tablename <> 'alembic_version'
        """,
        """
        SELECT concat_ws(' ', 'constraint', conrelid::regclass, conname,
                         pg_get_constraintdef(oid))
        FROM pg_constraint
        WHERE connamespace = 'gnosis'::regnamespace
          AND conrelid IS DISTINCT FROM to_regclass('gnosis.alembic_version')
        """,
        """
        SELECT pg_get_triggerdef(t.oid) FROM pg_trigger t
        JOIN pg_class c ON c.oid = t.tgrelid
        WHERE c.relnamespace = 'gnosis'::regnamespace AND NOT t.tgisinternal
        """,
        """
        SELECT pg_get_functiondef(oid) FROM pg_proc
        WHERE pronamespace = 'gnosis'::regnamespace AND prokind <> 'a'
        """,
    ]
    return {row[0] for query in queries for row in connection.exec_driver_sql(query)}

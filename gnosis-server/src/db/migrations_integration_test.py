"""Tests of the migrations themselves, and of how they are applied."""

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import text

from db import migrations, settings, throwaway_database
from db.migrations import IrreversibleError, MigrationError
from models import gnosis_model

FIRST = migrations.history()[0].revision


def migration(revision: str, down: str, up_sql: str, down_sql: str) -> str:
    return (
        "from alembic import op\n"
        f"revision = {revision!r}\ndown_revision = {down!r}\n"
        f"def upgrade():\n    op.execute({up_sql!r})\n"
        f"def downgrade():\n    op.execute({down_sql!r})\n"
    )


@pytest.fixture
def connection():
    """A connection to an empty database."""
    name = throwaway_database.new_name()
    with throwaway_database._connect("postgres") as admin:
        throwaway_database._execute(admin, "CREATE DATABASE {}", name)
    try:
        engine = settings.one_off_engine(name, throwaway_database.test_port())
        with engine.connect() as connection:
            yield connection
    finally:
        throwaway_database.drop(name)


@pytest.fixture
def versions(tmp_path, monkeypatch):
    """A copy of the migrations folder that a test can add to."""
    for file in migrations.VERSIONS_DIR.glob("*.py"):
        (tmp_path / file.name).write_text(file.read_text())
    monkeypatch.setattr(migrations, "VERSIONS_DIR", tmp_path)
    return tmp_path


def add_pinned(versions, revision="3000", down=None):
    down = down or migrations.history()[-1].revision
    (versions / f"{revision}_pinned.py").write_text(
        migration(
            revision,
            down,
            "ALTER TABLE gnosis.notes ADD pinned BOOL",
            "ALTER TABLE gnosis.notes DROP pinned",
        )
    )


def test_every_migration_can_be_undone_or_says_why_not(connection):
    for step in migrations.history():
        before = migrations.describe_schema(connection) if step.down_revision else set()
        migrations.upgrade(connection, step.revision)
        after = migrations.describe_schema(connection)
        savepoint = connection.begin_nested()
        try:
            migrations.undo_latest(connection)
        except IrreversibleError:
            savepoint.rollback()
            continue
        assert migrations.describe_schema(connection) == before
        migrations.upgrade(connection, step.revision)
        assert migrations.describe_schema(connection) == after


def test_models_match_the_schema(connection):
    """Tables, columns and keys. The models do not declare indexes or triggers."""
    migrations.upgrade(connection)
    context = MigrationContext.configure(
        connection,
        opts={
            "include_schemas": True,
            "version_table_schema": "gnosis",
            "include_name": lambda name, kind, _: kind != "schema" or name == "gnosis",
            "include_object": lambda _object, _name, kind, *_: kind != "index",
        },
    )
    assert compare_metadata(context, gnosis_model.Base.metadata) == []


def test_a_forked_history_is_refused(versions):
    latest = migrations.history()[-1].revision
    add_pinned(versions, "3000", latest)
    add_pinned(versions, "3001", latest)
    with pytest.raises(MigrationError, match="3000, 3001"):
        migrations.history()


def test_undo_reverts_only_the_latest(connection, versions):
    migrations.upgrade(connection)
    before = migrations.describe_schema(connection)
    latest = migrations.get_state(connection).applied
    add_pinned(versions)
    migrations.upgrade(connection)
    assert migrations.describe_schema(connection) != before
    migrations.undo_latest(connection)
    assert migrations.describe_schema(connection) == before
    assert migrations.get_state(connection).applied == latest


def test_the_first_migration_cannot_be_undone(connection):
    migrations.upgrade(connection, FIRST)
    with pytest.raises(IrreversibleError, match="all notes"):
        migrations.undo_latest(connection)


def test_a_failing_run_changes_nothing(connection, versions):
    migrations.upgrade(connection)
    connection.commit()
    before = migrations.describe_schema(connection)
    applied = migrations.get_state(connection).applied
    connection.commit()
    add_pinned(versions)
    (versions / "3001_broken.py").write_text(
        migration("3001", "3000", "CREATE NONSENSE", "")
    )
    with pytest.raises(Exception, match="NONSENSE"):
        migrations.upgrade(connection)
    connection.rollback()
    assert migrations.describe_schema(connection) == before
    assert migrations.get_state(connection).applied == applied


def test_require_current_accepts_an_up_to_date_database(connection):
    migrations.upgrade(connection)
    migrations.require_current(connection)


def test_require_current_refuses_an_empty_database(connection):
    with pytest.raises(MigrationError, match="migrate.py up"):
        migrations.require_current(connection)


def test_require_current_refuses_pending_migrations(connection, versions):
    migrations.upgrade(connection)
    add_pinned(versions)
    with pytest.raises(MigrationError, match="missing migrations: 3000.*up"):
        migrations.require_current(connection)


def test_require_current_refuses_a_newer_database(connection, versions):
    add_pinned(versions)
    migrations.upgrade(connection)
    (versions / "3000_pinned.py").unlink()
    with pytest.raises(MigrationError, match="has migration 3000.*Update"):
        migrations.require_current(connection)


def test_require_current_refuses_tables_without_a_history(connection):
    migrations.upgrade(connection)
    connection.execute(text("DROP TABLE gnosis.alembic_version"))
    with pytest.raises(MigrationError, match="migrate.py adopt"):
        migrations.require_current(connection)

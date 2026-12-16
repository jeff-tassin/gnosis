"""Tests for the migrate.py commands."""

import subprocess
from contextlib import suppress

import pytest
from sqlalchemy import text

import migrate
from db import backup, migrations, settings, throwaway_database
from db.migrations import MigrationError

FOLDER = "gnosis-server/migrations/versions"


@pytest.fixture
def database(monkeypatch):
    """An empty database that the commands use."""
    name = throwaway_database.new_name()
    with throwaway_database._connect("postgres") as admin:
        throwaway_database._execute(admin, "CREATE DATABASE {}", name)
    monkeypatch.setenv("GNOSIS_DB_NAME", name)
    yield name
    throwaway_database.drop(name)


def applied():
    with settings.one_off_engine().connect() as connection:
        return migrations.get_state(connection).applied


def execute(sql):
    with settings.one_off_engine().begin() as connection:
        connection.execute(text(sql))


def test_up_applies_everything_once(database, capsys):
    migrate.up(unmerged=False)
    assert applied() == migrations.history()[-1].revision
    capsys.readouterr()
    migrate.up(unmerged=False)
    assert "up to date" in capsys.readouterr().out


def test_new_follows_the_latest_migration(tmp_path, monkeypatch):
    latest = migrations.history()[-1]
    for file in migrations.VERSIONS_DIR.glob("*.py"):
        (tmp_path / file.name).write_text(file.read_text())
    monkeypatch.setattr(migrations, "VERSIONS_DIR", tmp_path)
    migrate.new("Add pinned notes!")
    created = migrations.history()[-1]
    assert created.down_revision == latest.revision
    assert created.path.endswith(f"{created.revision}_add_pinned_notes.py")


def test_adopt_starts_the_history_of_a_matching_database(database):
    with settings.one_off_engine().begin() as connection:
        migrations.upgrade(connection, migrations.history()[0].revision)
    execute("DROP TABLE gnosis.alembic_version")
    migrate.adopt(unmerged=False)
    assert applied() == migrations.history()[0].revision


def test_adopt_refuses_a_database_that_differs(database):
    with settings.one_off_engine().begin() as connection:
        migrations.upgrade(connection, migrations.history()[0].revision)
    execute("DROP TABLE gnosis.alembic_version")
    execute("DROP INDEX gnosis.idx_notes_project_id")
    with pytest.raises(MigrationError, match="missing: .*idx_notes_project_id"):
        migrate.adopt(unmerged=False)
    assert applied() is None


@pytest.fixture
def real_notes(database, monkeypatch):
    """Treat the test's database as the one to protect. Returns what happened."""
    events = []
    monkeypatch.setattr(settings, "DEFAULT_NAME", database)
    monkeypatch.setattr(migrate, "test_port", lambda: 0)
    monkeypatch.setattr(
        backup, "back_up", lambda version: events.append(("backup", version))
    )
    monkeypatch.setattr(migrate, "unmerged_reason", lambda _: "it is not merged")
    return events


def test_unmerged_migrations_are_refused(real_notes):
    with pytest.raises(MigrationError, match="it is not merged"):
        migrate.up(unmerged=False)
    assert applied() is None


def test_a_backup_is_made_even_with_unmerged(real_notes):
    migrate.up(unmerged=True)
    assert real_notes == []  # The database was empty.
    # Whether the latest migration can be undone does not matter here.
    with suppress(migrations.IrreversibleError):
        migrate.undo(unmerged=True)
    assert real_notes == [("backup", 16)]


def test_a_failed_backup_stops_the_run(real_notes, monkeypatch):
    migrate.up(unmerged=True)
    execute("DELETE FROM gnosis.alembic_version")

    def fail(_version):
        raise MigrationError("no backup")

    monkeypatch.setattr(backup, "back_up", fail)
    monkeypatch.setattr(migrations, "require_usable", lambda _: None)
    with pytest.raises(MigrationError, match="no backup"):
        migrate.up(unmerged=True)
    assert applied() is None


def git(directory, *arguments):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *arguments],
        cwd=directory,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def checkout(tmp_path):
    """A main checkout whose one migration is on origin/main."""
    origin, main = tmp_path / "origin.git", tmp_path / "main"
    git(tmp_path, "init", "--bare", "-b", "main", str(origin))
    git(tmp_path, "clone", str(origin), str(main))
    git(main, "checkout", "-B", "main")
    (main / FOLDER).mkdir(parents=True)
    (main / FOLDER / "1_first.py").write_text("first")
    git(main, "add", ".")
    git(main, "commit", "-m", "first")
    git(main, "push", "origin", "main")
    return main


def test_merged_migrations_are_allowed(checkout):
    assert migrate.unmerged_reason(checkout) is None


def test_a_migration_that_is_not_pushed_is_unmerged(checkout):
    (checkout / FOLDER / "2_second.py").write_text("second")
    assert "2_second.py" in (migrate.unmerged_reason(checkout) or "")
    git(checkout, "add", ".")
    git(checkout, "commit", "-m", "second")
    assert "2_second.py" in (migrate.unmerged_reason(checkout) or "")


def test_an_edited_migration_is_unmerged(checkout):
    (checkout / FOLDER / "1_first.py").write_text("edited")
    assert "1_first.py" in (migrate.unmerged_reason(checkout) or "")


def test_another_branch_is_unmerged(checkout):
    git(checkout, "checkout", "-b", "feature")
    assert "not on main" in (migrate.unmerged_reason(checkout) or "")


def test_a_worktree_is_unmerged(checkout, tmp_path):
    git(checkout, "worktree", "add", "-b", "feature", str(tmp_path / "wt"))
    assert "worktree" in (migrate.unmerged_reason(tmp_path / "wt") or "")


@pytest.fixture
def worktree_env(tmp_path, monkeypatch):
    """A worktree's .env. The slot is one that scripts/wt never gives out."""
    env_file = tmp_path / ".env"
    env_file.write_text("GNOSIS_PORT_SLOT=999\n")

    def read():
        lines = env_file.read_text().splitlines()
        return dict(line.split("=", 1) for line in lines)

    monkeypatch.setattr(migrate, "_ENV_FILE", env_file)
    monkeypatch.setattr(migrate, "read_env", read)
    yield read
    migrate._admin("DROP DATABASE IF EXISTS {} WITH (FORCE)", "gnosis_scratch_999")


def test_scratch_lifecycle(worktree_env, monkeypatch):
    name = "gnosis_scratch_999"
    users = text("SELECT count(*) FROM gnosis.users")

    def count():
        with settings.one_off_engine(name).connect() as connection:
            return connection.scalar(users)

    migrate.scratch(reset=False, drop=False)
    assert worktree_env()["GNOSIS_DB_NAME"] == name
    assert count() == 1

    with settings.one_off_engine(name).begin() as connection:
        connection.execute(
            text("INSERT INTO gnosis.users(username, password) VALUES ('a', 'a')")
        )
    migrate.scratch(reset=False, drop=False)
    assert count() == 2  # Kept.
    migrate.scratch(reset=True, drop=False)
    assert count() == 1

    migrate.scratch(reset=False, drop=True)
    assert worktree_env() == {"GNOSIS_PORT_SLOT": "999"}
    assert not migrate._exists(name)


def test_scratch_needs_a_worktree(monkeypatch):
    monkeypatch.setattr(migrate, "read_env", dict)
    with pytest.raises(MigrationError, match="Only a git worktree"):
        migrate.scratch(reset=False, drop=False)

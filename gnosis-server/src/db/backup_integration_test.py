"""Tests for the backup made before a migration."""

import subprocess

import pytest

from db import backup, settings, throwaway_database
from db.migrations import MigrationError


@pytest.fixture(autouse=True)
def backup_dir(tmp_path, monkeypatch):
    directory = tmp_path / "gnosis" / "backups"
    monkeypatch.setattr(backup, "BACKUP_DIR", directory)
    return directory


def fake_pg_dump(directory, version, exit_code=0):
    directory.mkdir(exist_ok=True)
    tool = directory / "pg_dump"
    tool.write_text(
        '#!/bin/sh\nif [ "$1" = --version ]; then'
        f' echo "pg_dump (PostgreSQL) {version}"; exit 0; fi\n'
        f"echo no luck >&2; exit {exit_code}\n"
    )
    tool.chmod(0o755)
    return tool


@pytest.fixture
def tools(tmp_path, monkeypatch):
    """Two places to find pg_dump: the PATH and Homebrew's folder."""
    on_path, homebrew = tmp_path / "path", tmp_path / "homebrew"
    monkeypatch.setattr(backup, "_HOMEBREW_DIRS", [homebrew])
    monkeypatch.setattr(backup.shutil, "which", lambda _: str(on_path / "pg_dump"))
    return on_path, homebrew


def test_a_pg_dump_that_is_too_old_is_passed_over(tools):
    on_path, homebrew = tools
    fake_pg_dump(on_path, "14.18 (Homebrew)")
    newer = fake_pg_dump(homebrew, "19.0")
    assert backup.find_pg_dump(16) == newer


def test_no_usable_pg_dump_is_an_error(tools):
    fake_pg_dump(tools[0], "14.18 (Homebrew)")
    with pytest.raises(MigrationError, match="brew install libpq"):
        backup.find_pg_dump(16)


def test_a_failed_backup_leaves_no_file(tools, backup_dir):
    fake_pg_dump(tools[0], "16.1", exit_code=1)
    with pytest.raises(MigrationError, match="no luck"):
        backup.back_up(16)
    assert list(backup_dir.iterdir()) == []


def test_only_the_latest_backups_are_kept(tools, backup_dir, monkeypatch):
    monkeypatch.setattr(backup, "KEPT", 2)
    fake_pg_dump(tools[0], "16.1")
    made = [backup.back_up(16) for _ in range(3)]
    assert sorted(backup_dir.iterdir()) == made[1:]


def test_a_backup_is_private_and_can_be_restored(backup_dir):
    """Needs a real pg_dump 16 or newer, as `up` on the gnosis database does."""
    path = backup.back_up(16)
    assert path.stat().st_mode & 0o777 == 0o600
    assert backup_dir.stat().st_mode & 0o777 == 0o700

    name = throwaway_database.new_name()
    with throwaway_database._connect("postgres") as admin:
        throwaway_database._execute(admin, "CREATE DATABASE {}", name)
    try:
        url = settings.url(name)
        result = subprocess.run(
            [
                str(backup.find_pg_dump(16).with_name("pg_restore")),
                f"--dbname={url.render_as_string(hide_password=False)}",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        with throwaway_database._connect(name) as connection:
            cursor = connection.cursor()
            cursor.execute("SELECT username FROM gnosis.users WHERE username = 'jeff'")
            assert cursor.fetchall() == [("jeff",)], result.stderr
        # Newer pg_restores set a parameter that version 16 does not have. That
        # error is harmless (README.md says so); there must be no other.
        errors = [line for line in result.stderr.splitlines() if "ERROR:" in line]
        assert all("transaction_timeout" in error for error in errors), errors
    finally:
        throwaway_database.drop(name)

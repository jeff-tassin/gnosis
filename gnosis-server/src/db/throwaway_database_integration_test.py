"""Integration tests for the per-run test databases."""

import time
import uuid

import psycopg2
import pytest

from db import throwaway_database


def _names() -> set[str]:
    with (
        throwaway_database._connect("postgres") as admin,
        admin.cursor() as cursor,
    ):
        cursor.execute("SELECT datname FROM pg_database")
        return {row[0] for row in cursor.fetchall()}


def _name_aged(seconds: int) -> str:
    return f"gnosis_test_{int(time.time()) - seconds}_{uuid.uuid4().hex[:8]}"


@pytest.fixture
def databases():
    """Names to drop after the test, whatever happened to them."""
    names: list[str] = []
    yield names
    for name in names:
        throwaway_database.drop(name)


def test_create_loads_the_schema_and_seed_data(databases):
    name = throwaway_database.new_name()
    databases.append(name)
    throwaway_database.create(name)
    with throwaway_database._connect(name) as connection, connection.cursor() as cursor:
        cursor.execute("SELECT username FROM gnosis.users")
        assert cursor.fetchall() == [("jeff",)]


def test_databases_do_not_share_data(databases):
    first, second = throwaway_database.new_name(), throwaway_database.new_name()
    databases += [first, second]
    throwaway_database.create(first)
    throwaway_database.create(second)
    with throwaway_database._connect(first) as connection, connection.cursor() as c:
        c.execute("DELETE FROM gnosis.projects")
    with throwaway_database._connect(second) as connection, connection.cursor() as c:
        c.execute("SELECT count(*) FROM gnosis.projects")
        assert c.fetchone() == (1,)


def test_drop_closes_open_connections(databases):
    name = throwaway_database.new_name()
    databases.append(name)
    throwaway_database.create(name)
    with throwaway_database._connect(name):
        throwaway_database.drop(name)
    assert name not in _names()


def test_create_drops_only_databases_older_than_a_day(databases):
    old, recent = _name_aged(25 * 60 * 60), _name_aged(23 * 60 * 60)
    databases += [old, recent]
    with throwaway_database._connect("postgres") as admin:
        for name in (recent, old):
            throwaway_database._execute(admin, "CREATE DATABASE {}", name)

    new = throwaway_database.new_name()
    databases.append(new)
    throwaway_database.create(new)

    names = _names()
    assert old not in names
    assert {recent, new} <= names


def test_a_failed_schema_load_leaves_no_database(databases, monkeypatch, tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "db_schema.sql").write_text("CREATE NONSENSE;")
    monkeypatch.setattr(throwaway_database, "_SERVER_ROOT", tmp_path)
    name = throwaway_database.new_name()
    databases.append(name)
    with pytest.raises(psycopg2.errors.SyntaxError):
        throwaway_database.create(name)
    assert name not in _names()


@pytest.mark.parametrize("name", ["gnosis", "postgres", "gnosis_test_1_ab; --"])
def test_other_names_are_refused(name):
    with pytest.raises(ValueError):
        throwaway_database.create(name)
    with pytest.raises(ValueError):
        throwaway_database.drop(name)

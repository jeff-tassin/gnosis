"""Integration tests for the test server and its shared database."""

import pytest

from db import settings, testing


def names() -> set[str]:
    with testing.connect("postgres") as admin, admin.cursor() as cursor:
        cursor.execute("SELECT datname FROM pg_database")
        return {row[0] for row in cursor.fetchall()}


def test_the_run_uses_the_shared_database_with_seed_data():
    assert settings.database_name() == "gnosis"
    with testing.connect("gnosis") as connection, connection.cursor() as cursor:
        cursor.execute("SELECT 1 FROM gnosis.users WHERE username = 'jeff'")
        assert cursor.fetchone() == (1,)


def test_the_settings_of_the_app_are_replaced(monkeypatch):
    monkeypatch.setenv("GNOSIS_DB_PORT", "5432")
    monkeypatch.setenv("GNOSIS_DB_NAME", "notes")
    monkeypatch.setenv("GNOSIS_TEST_DB_PORT", "")
    testing.use_test_server()
    assert (settings.port(), settings.database_name()) == (2345, "gnosis")
    monkeypatch.setenv("GNOSIS_TEST_DB_PORT", "2346")
    testing.use_test_server()
    assert settings.port() == 2346


def test_a_second_run_is_refused():
    """This test is itself part of a run, which holds the lock."""
    with testing.connect("gnosis") as connection, connection.cursor() as cursor:
        with (
            pytest.raises(testing.TestServerError, match="Another test run"),
            testing.test_run(),
        ):
            pass
        # Dropping the database would have closed this connection.
        cursor.execute("SELECT 1")


def test_a_server_without_the_marker_is_refused(monkeypatch):
    monkeypatch.setattr(testing, "_MARKER", "gnosis_no_such_marker")
    before = names()
    with pytest.raises(testing.TestServerError, match="not the test server"):
        testing.require_test_server()
    with (
        pytest.raises(testing.TestServerError, match="not the test server"),
        testing.test_run(),
    ):
        pass
    with (
        pytest.raises(testing.TestServerError, match="not the test server"),
        testing.scratch_database(),
    ):
        pass
    assert names() == before


def test_a_scratch_database_is_empty_and_then_dropped():
    with (
        testing.scratch_database() as name,
        testing.connect(name) as connection,
        connection.cursor() as cursor,
    ):
        cursor.execute("SELECT 1 FROM pg_namespace WHERE nspname = 'gnosis'")
        assert cursor.fetchone() is None
    assert name not in names()
    # A leftover from a killed run is replaced.
    with testing._admin() as admin:
        testing._execute(admin, "CREATE DATABASE {}", name)
    with testing.scratch_database():
        assert name in names()
    assert name not in names()

"""The test server: a Postgres of its own, on port 2345, for every test run.

Both suites use it: pytest through conftest.py, and the browser tests
(gnosis-client/e2e) through e2e_server.py. They share its `gnosis` database. Each
run rebuilds it from this checkout's migrations and scripts/seeders.sql and leaves
it in place at the end, so a failed run can be inspected. Only one run at a time
can use it.

The real notes are also in a database named `gnosis`, on another server. So before
anything is changed, the server must prove that it is the test server: it has an
empty database named `gnosis_test_server`, made when its container is created
(README.md).
"""

import os
from collections.abc import Iterator
from contextlib import contextmanager

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import connection as Connection

from db import migrations, settings

_DEFAULT_PORT = "2345"
_MARKER = "gnosis_test_server"
# Not settings.DEFAULT_NAME: that names the database migrate.py protects.
_SHARED = "gnosis"
_SCRATCH = "gnosis_scratch"
# Any number, as long as every run uses the same one.
_RUN_LOCK = 2345


class TestServerError(Exception):
    """The test server cannot be used. Nothing was changed."""


def use_test_server() -> None:
    """Point this process, and db/settings.py, at the shared test database.

    Deliberately replaces GNOSIS_DB_PORT and GNOSIS_DB_NAME if they are set: they
    name the database the app uses.
    """
    os.environ["GNOSIS_DB_PORT"] = (
        os.environ.get("GNOSIS_TEST_DB_PORT") or _DEFAULT_PORT
    )
    os.environ["GNOSIS_DB_NAME"] = _SHARED


@contextmanager
def test_run() -> Iterator[None]:
    """Rebuild the shared database and keep other runs out until the end."""
    with _admin() as admin:
        with admin.cursor() as cursor:
            # Postgres releases the lock when the connection closes, even if this
            # process is killed.
            cursor.execute("SELECT pg_try_advisory_lock(%s)", (_RUN_LOCK,))
            if cursor.fetchone() != (True,):
                raise TestServerError(
                    "Another test run is using the test database. Try again when it"
                    " has finished."
                )
        _recreate(admin, _SHARED)
        with settings.one_off_engine(_SHARED).begin() as connection:
            migrations.upgrade(connection)
            migrations.seed(connection)
        yield


@contextmanager
def scratch_database() -> Iterator[str]:
    """An extra, empty database for one test. Yields its name."""
    with _admin() as admin:
        _recreate(admin, _SCRATCH)
        try:
            yield _SCRATCH
        finally:
            _drop(admin, _SCRATCH)


def require_test_server() -> None:
    """Refuse any other server, such as the one with the real notes."""
    with _admin():
        pass


@contextmanager
def connect(database: str) -> Iterator[Connection]:
    """A connection in autocommit mode to a database on the configured server."""
    connection = psycopg2.connect(
        host=settings.host(),
        port=settings.port(),
        user="postgres",
        password="pass",
        dbname=database,
        connect_timeout=5,
    )
    # CREATE DATABASE and DROP DATABASE cannot run in a transaction.
    connection.autocommit = True
    try:
        yield connection
    finally:
        connection.close()


@contextmanager
def _admin() -> Iterator[Connection]:
    """A connection that may create and drop databases.

    Everything that does so must get its connection here, because this is what
    checks the server.
    """
    with connect("postgres") as admin:
        with admin.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (_MARKER,))
            if cursor.fetchone() is None:
                raise TestServerError(
                    f"The Postgres on port {settings.port()} is not the test server:"
                    f" it has no database named {_MARKER}. gnosis-server/README.md"
                    " says how to create the test server."
                )
        yield admin


def _recreate(admin: Connection, name: str) -> None:
    _drop(admin, name)
    # template0: template1 cannot be copied while anything is connected to it.
    _execute(admin, "CREATE DATABASE {} TEMPLATE template0", name)


def _drop(admin: Connection, name: str) -> None:
    """Drop a database, closing any connections still open to it."""
    _execute(admin, "DROP DATABASE IF EXISTS {} WITH (FORCE)", name)


def _execute(admin: Connection, statement: str, name: str) -> None:
    with admin.cursor() as cursor:
        cursor.execute(sql.SQL(statement).format(sql.Identifier(name)))

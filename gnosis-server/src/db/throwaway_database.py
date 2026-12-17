"""A new database for every test run, on the app's Postgres server.

Both suites use it: pytest through conftest.py, and the browser tests
(gnosis-client/e2e) through e2e_server.py. Each run builds its database from this
checkout's migrations and scripts/seeders.sql and drops it at the end, so runs
cannot affect each other or see an outdated schema.

The same server may hold the user's real notes. Only databases whose name has
the test format are ever created, dropped or given test users.
"""

import re
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import connection as Connection

from db import migrations, settings

# gnosis_test_<creation time, Unix seconds>_<random hex>. Leftovers are found and
# dated by this name. gnosis-client/e2e/server.ts builds names the same way.
_NAME_PATTERN = re.compile(r"gnosis_test_(\d+)_[0-9a-f]+")
_MAX_AGE_SECONDS = 24 * 60 * 60


def require_test_name(name: str) -> None:
    """Refuse any other database, such as the one with the real notes."""
    if not _NAME_PATTERN.fullmatch(name):
        raise ValueError(f"Not a test database name: {name}")


def new_name() -> str:
    return f"gnosis_test_{int(time.time())}_{uuid.uuid4().hex[:8]}"


def create(name: str) -> None:
    """Create a database with the current schema and seed data.

    First drops databases that killed runs left behind.
    """
    require_test_name(name)
    with _connect("postgres") as admin:
        _drop_leftovers(admin)
        # template0: template1 cannot be copied while anything is connected to it.
        _execute(admin, "CREATE DATABASE {} TEMPLATE template0", name)
    try:
        with settings.one_off_engine(name).begin() as connection:
            migrations.upgrade(connection)
            migrations.seed(connection)
    except BaseException:
        drop(name)
        raise


def drop(name: str) -> None:
    """Drop a test database, closing any connections still open to it."""
    require_test_name(name)
    with _connect("postgres") as admin:
        _execute(admin, "DROP DATABASE IF EXISTS {} WITH (FORCE)", name)


@contextmanager
def _connect(database: str) -> Iterator[Connection]:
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


def _execute(connection: Connection, statement: str, name: str) -> None:
    with connection.cursor() as cursor:
        cursor.execute(sql.SQL(statement).format(sql.Identifier(name)))


def _drop_leftovers(admin: Connection) -> None:
    oldest_kept = time.time() - _MAX_AGE_SECONDS
    with admin.cursor() as cursor:
        cursor.execute("SELECT datname FROM pg_database")
        names = [row[0] for row in cursor.fetchall()]
    for name in names:
        match = _NAME_PATTERN.fullmatch(name)
        if match is None or int(match.group(1)) >= oldest_kept:
            continue
        try:
            _execute(admin, "DROP DATABASE IF EXISTS {} WITH (FORCE)", name)
        except psycopg2.Error as error:
            # Most likely another run is dropping it too. Never fail a run on it.
            print(f"Could not drop leftover test database {name}: {error}")

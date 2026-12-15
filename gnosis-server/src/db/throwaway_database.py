"""A new database for every test run, in the test Postgres container.

Both suites use it: pytest through conftest.py, and the browser tests
(gnosis-client/e2e) through e2e_server.py. Each run builds its database from the
current scripts/db_schema.sql and scripts/seeders.sql and drops it at the end,
so runs cannot affect each other or see an outdated schema.
"""

import fcntl
import os
import re
import subprocess
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import connection as Connection

from ports import get_port

_SERVER_ROOT = Path(__file__).resolve().parents[2]
_COMPOSE_FILE = _SERVER_ROOT / "docker-compose.yml"
_DEFAULT_PORT = 2347

# gnosis_test_<creation time, Unix seconds>_<random hex>. Leftovers are found and
# dated by this name. gnosis-client/e2e/server.ts builds names the same way.
_NAME_PATTERN = re.compile(r"gnosis_test_(\d+)_[0-9a-f]+")
_MAX_AGE_SECONDS = 24 * 60 * 60


def use_test_server() -> None:
    """Point ConnectionManager at the test container, never the dev database.

    Deliberately replaces any GNOSIS_DB_PORT already set: that one names the
    database the app uses.
    """
    os.environ["GNOSIS_DB_PORT"] = str(_port())


def new_name() -> str:
    return f"gnosis_test_{int(time.time())}_{uuid.uuid4().hex[:8]}"


def create(name: str) -> None:
    """Create a database with the current schema and seed data.

    Starts the container if it is not running, and first drops databases that
    killed runs left behind.
    """
    if not _NAME_PATTERN.fullmatch(name):
        raise ValueError(f"Not a test database name: {name}")
    _ensure_container()
    with _connect("postgres") as admin:
        _drop_leftovers(admin)
        # template0: template1 cannot be copied while anything is connected to it.
        _execute(admin, "CREATE DATABASE {} TEMPLATE template0", name)
    try:
        with _connect(name) as connection, connection.cursor() as cursor:
            # db_schema.sql assumes the gnosis schema already exists.
            cursor.execute("CREATE SCHEMA gnosis")
            for script in ("db_schema.sql", "seeders.sql"):
                cursor.execute((_SERVER_ROOT / "scripts" / script).read_text())
    except BaseException:
        drop(name)
        raise


def drop(name: str) -> None:
    """Drop a test database, closing any connections still open to it."""
    if not _NAME_PATTERN.fullmatch(name):
        raise ValueError(f"Not a test database name: {name}")
    with _connect("postgres") as admin:
        _execute(admin, "DROP DATABASE IF EXISTS {} WITH (FORCE)", name)


def _port() -> int:
    return get_port("GNOSIS_TEST_DB_PORT", _DEFAULT_PORT)


@contextmanager
def _connect(database: str) -> Iterator[Connection]:
    connection = psycopg2.connect(
        host=os.environ.get("GNOSIS_DB_HOST", "localhost"),
        port=_port(),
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


def _is_up() -> bool:
    try:
        with _connect("postgres"):
            return True
    except psycopg2.OperationalError:
        return False


def _ensure_container() -> None:
    """Start the container unless something already answers on its port.

    In CI a Postgres service answers, so Docker Compose is never called.
    """
    if _is_up():
        return
    # Locked, so that two runs starting at once do not both create it.
    with _COMPOSE_FILE.open() as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if _is_up():
            return
        port_is_overridden = os.environ.get("GNOSIS_TEST_DB_PORT") not in (
            None,
            "",
            str(_DEFAULT_PORT),
        )
        if port_is_overridden and "COMPOSE_PROJECT_NAME" not in os.environ:
            # Compose would move this checkout's container to the other port,
            # under any test run that is using it. (A port slot sets both.)
            raise OSError(
                "GNOSIS_TEST_DB_PORT is set without COMPOSE_PROJECT_NAME."
                " Set both to run a second test database."
            )
        try:
            result = subprocess.run(
                ["docker", "compose", "up", "-d", "--wait"],
                cwd=_SERVER_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
        except FileNotFoundError as error:
            raise OSError(
                "The test database is not running, and Docker is not installed"
                " to start it."
            ) from error
        if result.returncode != 0:
            raise OSError(f"Could not start the test database:\n{result.stderr}")

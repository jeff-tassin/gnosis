import os

import psycopg2
import pytest

from db import throwaway_database

# Every run gets its own database, never the one the app uses (see
# src/db/throwaway_database.py). It is created before collection,
# because ConnectionManager connects when the test modules import the server.

_database = pytest.StashKey[str]()


def pytest_sessionstart(session: pytest.Session) -> None:
    name = throwaway_database.new_name()
    try:
        throwaway_database.create(name)
    except psycopg2.OperationalError as error:
        pytest.exit(
            f"Could not create the test database. Is PostgreSQL running?\n{error}",
            returncode=pytest.ExitCode.USAGE_ERROR,
        )
    os.environ["GNOSIS_DB_NAME"] = name
    session.config.stash[_database] = name


def pytest_sessionfinish(session: pytest.Session) -> None:
    name = session.config.stash.get(_database, None)
    if name is not None:
        throwaway_database.drop(name)

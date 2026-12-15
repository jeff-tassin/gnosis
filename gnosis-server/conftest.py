import os

import pytest

from db import throwaway_database

# Every run gets its own database in the test container, never the dev database
# on 5432 (see src/db/throwaway_database.py). It is created before collection,
# because ConnectionManager connects when the test modules import the server.

_database = pytest.StashKey[str]()


def pytest_sessionstart(session: pytest.Session) -> None:
    name = throwaway_database.new_name()
    throwaway_database.use_test_server()
    throwaway_database.create(name)
    os.environ["GNOSIS_DB_NAME"] = name
    session.config.stash[_database] = name


def pytest_sessionfinish(session: pytest.Session) -> None:
    name = session.config.stash.get(_database, None)
    if name is not None:
        throwaway_database.drop(name)

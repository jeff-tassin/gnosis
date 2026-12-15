import os

import pytest

from db import throwaway_database
from ports import NoPortSlotError

# Every run gets its own database in the test container, never the dev database
# on 5432 (see src/db/throwaway_database.py). It is created before collection,
# because ConnectionManager connects when the test modules import the server.

_database = pytest.StashKey[str]()


def pytest_sessionstart(session: pytest.Session) -> None:
    name = throwaway_database.new_name()
    try:
        throwaway_database.use_test_server()
    except NoPortSlotError as error:
        pytest.exit(str(error), returncode=pytest.ExitCode.USAGE_ERROR)
    throwaway_database.create(name)
    os.environ["GNOSIS_DB_NAME"] = name
    session.config.stash[_database] = name


def pytest_sessionfinish(session: pytest.Session) -> None:
    name = session.config.stash.get(_database, None)
    if name is not None:
        throwaway_database.drop(name)

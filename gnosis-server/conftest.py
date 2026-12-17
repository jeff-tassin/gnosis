from contextlib import AbstractContextManager

import psycopg2
import pytest

from db import testing

# Tests run on the test server, never the one the app uses (src/db/testing.py).
# Its database is rebuilt before collection, because ConnectionManager connects
# when the test modules import the server.

_run = pytest.StashKey[AbstractContextManager[None]]()


def pytest_sessionstart(session: pytest.Session) -> None:
    testing.use_test_server()
    run = testing.test_run()
    try:
        run.__enter__()
    except testing.TestServerError as error:
        pytest.exit(str(error), returncode=pytest.ExitCode.USAGE_ERROR)
    except psycopg2.OperationalError as error:
        pytest.exit(
            "Could not reach the test server. Is it running? gnosis-server/README.md"
            f" says how to start it.\n{error}",
            returncode=pytest.ExitCode.USAGE_ERROR,
        )
    session.config.stash[_run] = run


def pytest_sessionfinish(session: pytest.Session) -> None:
    run = session.config.stash.get(_run, None)
    if run is not None:
        run.__exit__(None, None, None)

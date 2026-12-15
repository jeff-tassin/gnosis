"""The server for the browser tests (gnosis-client/e2e), on its own database.

Playwright starts it and names the database in GNOSIS_DB_NAME. The database is
created before the server starts and dropped when Playwright stops it.
"""

import os
import signal
import sys
from types import FrameType

import uvicorn

from db import throwaway_database


def _stop(_signal: int, _frame: FrameType | None) -> None:
    # The signal can arrive twice: from Playwright and passed on by `uv run`.
    # The second must not interrupt dropping the database.
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    sys.exit(0)


def main() -> None:
    name = os.environ["GNOSIS_DB_NAME"]
    port = int(os.environ["GNOSIS_SERVER_PORT"])
    throwaway_database.use_test_server()
    # Uvicorn handles SIGTERM while it runs, then raises it again for this
    # handler, so the `finally` below runs either way.
    signal.signal(signal.SIGTERM, _stop)
    throwaway_database.create(name)
    try:
        # Imported here because ConnectionManager connects on import.
        from main import app

        uvicorn.run(app, host="0.0.0.0", port=port)
    finally:
        throwaway_database.drop(name)


if __name__ == "__main__":
    main()

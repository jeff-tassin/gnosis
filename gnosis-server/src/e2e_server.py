"""The server for the browser tests (gnosis-client/e2e), on the test database.

Playwright starts it and stops it. The database is rebuilt before the server
starts, and kept from other test runs until it stops (db/testing.py).
"""

import os
import sys

import psycopg2
import uvicorn

from db import testing


def main() -> None:
    port = int(os.environ["GNOSIS_SERVER_PORT"])
    testing.use_test_server()
    try:
        with testing.test_run():
            # Imported here because ConnectionManager connects on import.
            from main import app

            uvicorn.run(app, host="0.0.0.0", port=port)
    except testing.TestServerError as error:
        sys.exit(str(error))
    except psycopg2.OperationalError as error:
        sys.exit(
            "Could not reach the test server. Is it running? gnosis-server/README.md"
            f" says how to start it.\n{error}"
        )


if __name__ == "__main__":
    main()

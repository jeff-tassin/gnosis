import os

# Tests run against the throwaway test database from docker-compose.yml, never
# the dev database on 5432. Its host port is 2347 unless GNOSIS_TEST_DB_PORT
# says otherwise — the same variable docker-compose.yml publishes the port
# under, so a second checkout (a git worktree) sets it once for both. Set here,
# at conftest import, because ConnectionManager reads GNOSIS_DB_PORT when the
# test modules import the server. setdefault so an explicit GNOSIS_DB_PORT in
# the environment still wins.
os.environ.setdefault("GNOSIS_DB_PORT", os.environ.get("GNOSIS_TEST_DB_PORT", "2347"))

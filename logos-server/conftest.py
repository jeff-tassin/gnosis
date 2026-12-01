import os

# Tests run against the throwaway test database from docker-compose.yml
# (port 2347), never the dev database on 5432. Set here, at conftest import,
# because ConnectionManager reads LOGOS_DB_PORT when the test modules import
# the server. setdefault so an explicit LOGOS_DB_PORT in the environment still
# wins.
os.environ.setdefault("LOGOS_DB_PORT", "2347")

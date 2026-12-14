"""Create or remove a user for the browser tests (gnosis-client/e2e).

Run from the server project root:
    PYTHONPATH=src uv run python src/e2e_user.py create <username> <password>
    PYTHONPATH=src uv run python src/e2e_user.py delete <username>

`create` makes the user the way create_user.py does, with the starter project.
`delete` removes the user and everything they own.
"""

import argparse
import os
import sys

# Like conftest.py: the throwaway test database from docker-compose.yml, never
# the dev database on 5432. Set before ConnectionManager reads GNOSIS_DB_PORT.
os.environ.setdefault("GNOSIS_DB_PORT", os.environ.get("GNOSIS_TEST_DB_PORT", "2347"))

from sqlalchemy import func, select

from create_user import add_user
from db.connection_manager import ConnectionManager, get_gnosis_session
from models.gnosis_model import UserModel
from routes.test_helpers import delete_user


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage browser-test users")
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create")
    create.add_argument("username")
    # On the command line, unlike create_user.py: a throwaway password for a
    # throwaway user in the test database.
    create.add_argument("password")
    delete = commands.add_parser("delete")
    delete.add_argument("username")
    args = parser.parse_args()

    ConnectionManager.initialize()
    with get_gnosis_session() as session:
        user_id = session.scalar(
            select(UserModel.id).where(
                func.lower(UserModel.username) == args.username.lower()
            )
        )
        if args.command == "create":
            if user_id is not None:
                print(f"User '{args.username}' already exists", file=sys.stderr)
                return 1
            add_user(session, args.username, args.password)
            session.commit()
            return 0

    # delete: a user that is already gone is not an error.
    if user_id is not None:
        delete_user(user_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())

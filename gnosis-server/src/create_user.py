"""Create a Gnosis user (there is no sign-up page) with a starter project.

Run from the server project root:
    PYTHONPATH=src uv run python src/create_user.py <username> [--first-name NAME]

The password is prompted for, never passed on the command line.
"""

import argparse
import getpass
import sys

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from auth.auth_utils import hash_password
from db.connection_manager import ConnectionManager, get_gnosis_session
from models.gnosis_model import ProjectModel, UserModel


def add_user(
    session: Session, username: str, password: str, first_name: str | None = None
) -> UserModel:
    """Add a user and their starter project to the session, without committing."""
    user = UserModel(
        username=username,
        first_name=first_name,
        password=hash_password(password),
    )
    session.add(user)
    session.flush()
    session.add(ProjectModel(name="Personal", user_id=user.id))
    return user


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a Gnosis user")
    parser.add_argument("username")
    parser.add_argument("--first-name", default=None)
    args = parser.parse_args()

    username = args.username.strip()
    if not username:
        print("Username must not be empty", file=sys.stderr)
        return 1

    password = getpass.getpass("Password: ")
    if not password or password != getpass.getpass("Repeat password: "):
        print("Passwords are empty or do not match", file=sys.stderr)
        return 1

    ConnectionManager.initialize()
    with get_gnosis_session() as session:
        exists = session.scalar(
            select(UserModel.id).where(
                func.lower(UserModel.username) == username.lower()
            )
        )
        if exists is not None:
            print(f"User '{username}' already exists", file=sys.stderr)
            return 1

        add_user(session, username, password, args.first_name)
        session.commit()

    print(f"Created user '{username}' with project 'Personal'")
    return 0


if __name__ == "__main__":
    sys.exit(main())

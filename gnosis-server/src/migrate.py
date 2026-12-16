"""Change the database schema with migrations.

Run from the server project root:
    PYTHONPATH=src uv run python src/migrate.py <command>

  new <name>        create an empty migration to fill in
  up                apply every pending migration
  undo              revert the latest applied migration
  status            list the migrations and which are applied
  scratch           give this git worktree a database of its own, with seed data
  scratch --reset   rebuild it from the current migrations
  scratch --drop    remove it
  adopt             start the history of a database built from the old db_schema.sql

The `gnosis` database holds real notes. `up`, `undo` and `adopt` change it only
from the main checkout, on main, when every migration is on origin/main.
--unmerged skips that check. `up` and `undo` back it up first, to
~/.gnosis/backups.
"""

import argparse
import re
import subprocess
import sys
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from alembic import command
from sqlalchemy import Connection, text
from sqlalchemy.exc import OperationalError

from db import backup, migrations, settings
from db.migrations import COMMAND, MigrationError
from db.throwaway_database import test_port
from ports import NoPortSlotError, read_env

_CHECKOUT = Path(__file__).resolve().parents[2]
_ENV_FILE = _CHECKOUT / "gnosis-server" / ".env"


def new(name: str) -> None:
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    if not slug:
        raise MigrationError("The name needs at least one letter or digit.")
    migrations.history()  # Fails if the history has forked.
    revision = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    # Prints the path of the new file.
    command.revision(migrations.config(), message=slug, rev_id=revision)


def up(unmerged: bool) -> None:
    with _connection() as connection:
        state = migrations.get_state(connection)
        migrations.require_usable(state)
        if not state.pending:
            print(f"{settings.database_name()} is up to date.")
            return
        _protect_real_notes(connection, unmerged, save=state.has_tables)
        migrations.upgrade(connection)
    for migration in state.pending:
        print(f"Applied {_label(migration)}")


def undo(unmerged: bool) -> None:
    with _connection() as connection:
        state = migrations.get_state(connection)
        migrations.require_usable(state)
        if state.applied is None:
            raise MigrationError("No migration has been applied.")
        _protect_real_notes(connection, unmerged, save=True)
        migrations.undo_latest(connection)
    print(f"Reverted {state.applied}")


def status() -> None:
    with _connection() as connection:
        state = migrations.get_state(connection)
    print(f"Database {settings.database_name()} on port {settings.port()}")
    pending = {migration.revision for migration in state.pending}
    for migration in migrations.history():
        if state.is_ahead:
            mark = "unknown"
        else:
            mark = "pending" if migration.revision in pending else "applied"
        print(f"  {mark}  {_label(migration)}")
    migrations.require_usable(state)


def adopt(unmerged: bool) -> None:
    with _connection() as connection:
        state = migrations.get_state(connection)
        if state.applied is not None:
            raise MigrationError("The database already has a migration history.")
        if not state.has_tables:
            raise MigrationError(f"The database is empty. Run `{COMMAND} up`.")
        _protect_real_notes(connection, unmerged, save=False)
        first = migrations.history()[0].revision
        expected = _schema_after(first)
        actual = migrations.describe_schema(connection)
        if actual != expected:
            lines = [f"  missing: {item}" for item in sorted(expected - actual)]
            lines += [f"  extra: {item}" for item in sorted(actual - expected)]
            raise MigrationError(
                "The database does not match the first migration, so nothing was"
                " changed:\n" + "\n".join(lines)
            )
        migrations.mark_applied(connection, first)
    print(f"{settings.database_name()} now has a history, starting at {first}.")


def scratch(reset: bool, drop: bool) -> None:
    slot = read_env().get("GNOSIS_PORT_SLOT")
    if slot is None:
        raise MigrationError(
            "Only a git worktree with a port slot can have a scratch database. See"
            " `scripts/wt --help`."
        )
    name = f"gnosis_scratch_{slot}"
    recorded = read_env().get("GNOSIS_DB_NAME") == name
    if recorded and not (reset or drop) and _exists(name):
        print(f"This worktree already uses {name}. --reset rebuilds it.")
        return
    # Also clears what a removed worktree with the same slot left behind.
    _admin("DROP DATABASE IF EXISTS {} WITH (FORCE)", name)
    _record_scratch(None)
    if drop:
        print(f"Dropped {name}")
        return
    _admin("CREATE DATABASE {} TEMPLATE template0", name)
    try:
        with settings.one_off_engine(name).begin() as connection:
            migrations.upgrade(connection)
            migrations.seed(connection)
    except BaseException:
        _admin("DROP DATABASE IF EXISTS {} WITH (FORCE)", name)
        raise
    _record_scratch(name)
    print(f"Created {name}. The server in this worktree now uses it.")
    print("Log in as jeff, password pass.")


def unmerged_reason(checkout: Path) -> str | None:
    """Why this checkout's migrations may not all be merged, or None."""
    if not (checkout / ".git").is_dir():
        return "this is a git worktree, not the main checkout"
    if _git(checkout, "branch", "--show-current") != "main":
        return "the main checkout is not on main"
    # Without a network the last fetch decides, which can only be too strict.
    subprocess.run(
        ["git", "fetch", "--quiet", "origin", "main"],
        cwd=checkout,
        capture_output=True,
        check=False,
    )
    folder = "gnosis-server/migrations/versions"
    merged = {}
    for line in _git(checkout, "ls-tree", "origin/main", f"{folder}/").splitlines():
        details, _, path = line.partition("\t")
        merged[path] = details.split()[2]
    for file in sorted((checkout / folder).glob("*.py")):
        path = file.relative_to(checkout).as_posix()
        if merged.get(path) != _git(checkout, "hash-object", path):
            return f"{file.name} is not on origin/main, or differs from it"
    return None


def _protect_real_notes(connection: Connection, unmerged: bool, save: bool) -> None:
    """Before changing `gnosis`: refuse unmerged migrations, then back it up.

    Other databases, and the `gnosis` in the test container, hold nothing to
    protect.
    """
    if (
        settings.database_name() != settings.DEFAULT_NAME
        or settings.port() == test_port()
    ):
        return
    reason = None if unmerged else unmerged_reason(_CHECKOUT)
    if reason:
        raise MigrationError(
            f"The gnosis database takes only merged migrations, and {reason}.\n"
            f"To try a migration in a worktree, run `{COMMAND} scratch` there."
            " --unmerged overrides this check."
        )
    if save:
        version = connection.dialect.server_version_info
        assert version is not None  # Known once connected.
        print(f"Backed up to {backup.back_up(version[0])}")


@contextmanager
def _connection() -> Iterator[Connection]:
    """The configured database, in one transaction."""
    with settings.one_off_engine().begin() as connection:
        yield connection


def _admin(statement: str, name: str) -> None:
    """Run a statement that cannot run in a transaction."""
    engine = settings.one_off_engine("postgres")
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as admin:
        quoted = engine.dialect.identifier_preparer.quote_identifier(name)
        admin.exec_driver_sql(statement.format(quoted))


def _exists(name: str) -> bool:
    with settings.one_off_engine("postgres").connect() as admin:
        query = text("SELECT 1 FROM pg_database WHERE datname = :name")
        return admin.scalar(query, {"name": name}) is not None


def _schema_after(revision: str) -> set[str]:
    """The schema a migration leads to, found by building it."""
    name = f"gnosis_adopt_{uuid.uuid4().hex[:8]}"
    _admin("CREATE DATABASE {} TEMPLATE template0", name)
    try:
        with settings.one_off_engine(name).begin() as connection:
            migrations.upgrade(connection, revision)
            return migrations.describe_schema(connection)
    finally:
        _admin("DROP DATABASE IF EXISTS {} WITH (FORCE)", name)


def _record_scratch(name: str | None) -> None:
    lines = _ENV_FILE.read_text().splitlines()
    lines = [line for line in lines if not line.startswith("GNOSIS_DB_NAME=")]
    if name:
        lines.append(f"GNOSIS_DB_NAME={name}")
    _ENV_FILE.write_text("\n".join(lines) + "\n")


def _git(checkout: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", *arguments], cwd=checkout, capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        raise MigrationError(f"git {arguments[0]} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def _label(migration: migrations.Script) -> str:
    return Path(migration.path).stem


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("new").add_argument("name")
    for name in ("up", "undo", "adopt"):
        commands.add_parser(name).add_argument("--unmerged", action="store_true")
    commands.add_parser("status")
    options = commands.add_parser("scratch").add_mutually_exclusive_group()
    options.add_argument("--reset", action="store_true")
    options.add_argument("--drop", action="store_true")
    args = parser.parse_args()
    try:
        match args.command:
            case "new":
                new(args.name)
            case "up":
                up(args.unmerged)
            case "undo":
                undo(args.unmerged)
            case "adopt":
                adopt(args.unmerged)
            case "scratch":
                scratch(args.reset, args.drop)
            case _:
                status()
    except (MigrationError, NoPortSlotError) as error:
        sys.exit(f"migrate: {error}")
    except OperationalError as error:
        sys.exit(f"migrate: the database refused: {error.orig}")


if __name__ == "__main__":
    main()

"""Which database this checkout uses."""

import os

from sqlalchemy import URL, Engine, NullPool, create_engine

from ports import read_env

DEFAULT_NAME = "gnosis"


def host() -> str:
    return os.environ.get("GNOSIS_DB_HOST", "localhost")


def port() -> int:
    return int(os.environ.get("GNOSIS_DB_PORT", "5432"))


def database_name() -> str:
    """The environment variable, else the worktree's scratch database, else gnosis.

    `migrate.py scratch` records the scratch database in the worktree's .env.
    """
    return (
        os.environ.get("GNOSIS_DB_NAME")
        or read_env().get("GNOSIS_DB_NAME")
        or DEFAULT_NAME
    )


def url(name: str | None = None, on_port: int | None = None) -> URL:
    return URL.create(
        "postgresql",
        username="postgres",
        password="pass",
        host=host(),
        port=on_port or port(),
        database=name or database_name(),
    )


def one_off_engine(name: str | None = None, on_port: int | None = None) -> Engine:
    """An engine that keeps no connections open, for scripts."""
    return create_engine(url(name, on_port), poolclass=NullPool)

"""Which database the app uses."""

import os

from sqlalchemy import URL, Engine, NullPool, create_engine

DEFAULT_NAME = "gnosis"


def host() -> str:
    return os.environ.get("GNOSIS_DB_HOST", "localhost")


def port() -> int:
    return int(os.environ.get("GNOSIS_DB_PORT", "5432"))


def database_name() -> str:
    return os.environ.get("GNOSIS_DB_NAME") or DEFAULT_NAME


def url(name: str | None = None) -> URL:
    return URL.create(
        "postgresql",
        username="postgres",
        password="pass",
        host=host(),
        port=port(),
        database=name or database_name(),
    )


def one_off_engine(name: str | None = None) -> Engine:
    """An engine that keeps no connections open, for scripts."""
    return create_engine(url(name), poolclass=NullPool)

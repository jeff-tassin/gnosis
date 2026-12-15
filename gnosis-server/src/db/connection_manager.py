import os
from collections.abc import Generator, Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker


class ConnectionManager:
    database_url: str | None = None
    engine: Engine | None = None
    session_maker: sessionmaker | None = None

    @classmethod
    def initialize(cls):
        """The host defaults to localhost, the port to 5432 and the database to
        gnosis; override them with the ``GNOSIS_DB_HOST``, ``GNOSIS_DB_PORT`` and
        ``GNOSIS_DB_NAME`` environment variables. Test runs set the port and the
        name (throwaway_database.py)."""
        if cls.database_url:
            raise OSError("Connection manager already initialized")

        db_host = os.environ.get("GNOSIS_DB_HOST", "localhost")
        db_port = int(os.environ.get("GNOSIS_DB_PORT", "5432"))
        db_name = os.environ.get("GNOSIS_DB_NAME", "gnosis")

        database_url = f"postgresql://postgres:pass@{db_host}:{db_port}/{db_name}"

        cls.database_url = database_url
        cls.engine = create_engine(database_url, echo=False)
        cls.session_maker = sessionmaker(
            autocommit=False, autoflush=False, bind=cls.engine
        )

        print(f"Database URL: {cls.engine.url.render_as_string(hide_password=True)}")

        try:
            with cls.engine.connect() as connection:
                schema_exists = connection.execute(
                    text(
                        "SELECT EXISTS (SELECT 1 FROM information_schema.schemata"
                        " WHERE schema_name = 'gnosis')"
                    )
                ).scalar()
        except OperationalError as error:
            raise OSError(
                f"Cannot connect to the database at {db_host}:{db_port}/{db_name}"
                " — is PostgreSQL running?"
            ) from error

        if not schema_exists:
            raise OSError(
                "Connected to the database, but the 'gnosis' schema does not exist."
                " Run scripts/db_schema.sql to create it."
            )

    @classmethod
    def get_session_maker(cls) -> sessionmaker:
        if cls.session_maker is None:
            raise ValueError("Session maker is not initialized")
        return cls.session_maker

    @classmethod
    def get_engine(cls) -> Engine:
        if cls.engine is None:
            raise ValueError("Engine is not initialized")
        return cls.engine


def gnosis_session_generator() -> Generator[Session]:
    """Generator for FastAPI Depends()."""
    session = ConnectionManager.get_session_maker()()
    try:
        yield session
    finally:
        session.close()


@contextmanager
def get_gnosis_session() -> Iterator[Session]:
    """Context manager for use with 'with' blocks."""
    session = ConnectionManager.get_session_maker()()
    try:
        yield session
    finally:
        session.close()

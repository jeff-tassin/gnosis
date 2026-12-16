from collections.abc import Generator, Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from db import migrations, settings


class ConnectionManager:
    database_url: str | None = None
    engine: Engine | None = None
    session_maker: sessionmaker | None = None

    @classmethod
    def initialize(cls):
        """Connect to the database that db/settings.py picks.

        Raises OSError if it cannot be reached, or does not have exactly this
        checkout's migrations."""
        if cls.database_url:
            raise OSError("Connection manager already initialized")

        url = settings.url()
        database_url = url.render_as_string(hide_password=False)

        cls.database_url = database_url
        cls.engine = create_engine(database_url, echo=False)
        cls.session_maker = sessionmaker(
            autocommit=False, autoflush=False, bind=cls.engine
        )

        print(f"Database URL: {cls.engine.url.render_as_string(hide_password=True)}")

        try:
            with cls.engine.connect() as connection:
                migrations.require_current(connection)
        except OperationalError as error:
            raise OSError(
                f"Cannot connect to the database at {url.host}:{url.port}"
                f"/{url.database} — is PostgreSQL running, and does the database"
                " exist?"
            ) from error
        except migrations.MigrationError as error:
            raise OSError(f"Cannot use database {url.database}. {error}") from error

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

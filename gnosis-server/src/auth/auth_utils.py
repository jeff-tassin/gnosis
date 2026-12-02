import hashlib
import secrets
from typing import Annotated, Protocol

import bcrypt
from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Mapped, Session

from db.connection_manager import gnosis_session_generator
from models.gnosis_model import SessionModel, UserModel

SESSION_COOKIE = "gnosis_session"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its bcrypt hash."""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def new_session_token() -> str:
    """A fresh, unguessable session token for the cookie."""
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    """The digest stored in gnosis.sessions for a cookie token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def get_current_user(
    token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    session: Session = Depends(gnosis_session_generator),
) -> UserModel:
    """Get the current authenticated user from the session cookie."""
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    stmt = (
        select(UserModel)
        .join(SessionModel, SessionModel.user_id == UserModel.id)
        .where(SessionModel.token_hash == hash_session_token(token))
    )
    user = session.execute(stmt).scalar()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    session.rollback()

    return user


# Convenience alias so routes can inject the authenticated user without spelling
# out the Depends wiring: `user: CurrentUser`.
CurrentUser = Annotated[UserModel, Depends(get_current_user)]


class UserOwned(Protocol):
    """Any model with a user_id column."""

    user_id: Mapped[int]


def get_owned[T: UserOwned](
    session: Session,
    model: type[T],
    entity_id: object,
    user: UserModel,
    *,
    detail: str = "Not found",
) -> T:
    """Load a user-owned entity by primary key, enforcing ownership.

    Returns the row only when it exists and its ``user_id`` matches ``user``.
    A missing row and a row owned by someone else are treated identically: both
    raise 404, so the API never reveals the existence of another user's resource.
    """
    entity = session.get(model, entity_id)
    if entity is None or entity.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
    return entity

from fastapi import APIRouter, Cookie, Depends, Response, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from auth.auth_utils import (
    SESSION_COOKIE,
    hash_session_token,
    new_session_token,
    verify_password,
)
from auth.AuthenticationError import AuthenticationError
from db.connection_manager import gnosis_session_generator
from models.gnosis_model import SessionModel, UserModel
from routes.api_schemas import LoginRequest, LoginResponse

router = APIRouter(prefix="/login", tags=["auth"])

# Verified when the username is unknown so the response takes as long as a
# real password check and does not reveal which usernames exist.
_DUMMY_HASH = "$2b$12$BYqAOxT5goQxoTMJfa/kYePnsmLDsQ4nE6TAtdP4RbAZmxouNAWoS"


@router.post("", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    response: Response,
    session: Session = Depends(gnosis_session_generator),
) -> LoginResponse:
    stmt = select(UserModel).where(
        func.lower(UserModel.username) == payload.username.strip().lower()
    )
    user = session.execute(stmt).scalar()

    password_ok = verify_password(
        payload.password, user.password if user else _DUMMY_HASH
    )
    if not user or not password_ok:
        raise AuthenticationError()

    token = new_session_token()
    session.add(SessionModel(token_hash=hash_session_token(token), user_id=user.id))
    session.commit()

    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
    )

    return LoginResponse(
        message="Login successful",
        username=user.username,
        first_name=user.first_name or user.username,
    )


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    session: Session = Depends(gnosis_session_generator),
) -> None:
    if token:
        session.execute(
            delete(SessionModel).where(
                SessionModel.token_hash == hash_session_token(token)
            )
        )
        session.commit()
    response.delete_cookie(key=SESSION_COOKIE, httponly=True, samesite="lax")

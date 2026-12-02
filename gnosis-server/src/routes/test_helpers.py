"""Shared helpers for the integration tests (not a test module itself)."""

import uuid

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from auth.auth_utils import hash_password
from db.connection_manager import get_gnosis_session
from models.gnosis_model import NoteModel, ProjectModel, TagModel, UserModel


def unique(prefix: str) -> str:
    """A name that cannot collide with other tests or earlier runs."""
    return f"{prefix} {uuid.uuid4().hex[:8]}"


def create_user(username: str, password: str) -> int:
    with get_gnosis_session() as session:
        user = UserModel(username=username, password=hash_password(password))
        session.add(user)
        session.commit()
        return user.id


def delete_user(user_id: int) -> None:
    """Remove a test user and everything they own."""
    with get_gnosis_session() as session:
        session.execute(delete(NoteModel).where(NoteModel.user_id == user_id))
        session.execute(delete(TagModel).where(TagModel.user_id == user_id))
        session.execute(delete(ProjectModel).where(ProjectModel.user_id == user_id))
        user = session.scalar(select(UserModel).where(UserModel.id == user_id))
        if user is not None:
            session.delete(user)
        session.commit()


def log_in(app, username: str, password: str) -> TestClient:
    """A client holding a session cookie for the given user."""
    client = TestClient(app)
    response = client.post(
        "/api/login", json={"username": username, "password": password}
    )
    assert response.status_code == 200
    return client


def create_project(client: TestClient, name: str) -> dict:
    response = client.post("/api/projects", json={"name": name})
    assert response.status_code == 201
    return response.json()


def create_note(
    client: TestClient, project_id: int, title: str, note: str = ""
) -> dict:
    response = client.post(
        "/api/notes", json={"title": title, "note": note, "project_id": project_id}
    )
    assert response.status_code == 201
    return response.json()

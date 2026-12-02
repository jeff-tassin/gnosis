"""Integration tests for login, logout, and the session cookie.

Runs against the test Postgres database (docker-compose.yml, port 2347)
through the FastAPI app.

Run from the server project root:
    PYTHONPATH=src uv run pytest src/routes/login_integration_test.py
"""

from fastapi.testclient import TestClient

from main import app
from routes.test_helpers import log_in


def test_me_requires_a_session():
    client = TestClient(app)
    assert client.get("/api/me").status_code == 401
    assert client.get("/api/notes").status_code == 401
    assert client.get("/api/projects").status_code == 401
    assert client.get("/api/tags").status_code == 401


def test_bad_credentials_are_rejected():
    client = TestClient(app)
    wrong_password = client.post(
        "/api/login", json={"username": "jeff", "password": "nope"}
    )
    assert wrong_password.status_code == 401
    unknown_user = client.post(
        "/api/login", json={"username": "nobody-here", "password": "pass"}
    )
    assert unknown_user.status_code == 401
    assert client.get("/api/me").status_code == 401


def test_login_then_logout():
    client = log_in(app, "jeff", "pass")
    me = client.get("/api/me")
    assert me.status_code == 200
    assert me.json()["username"] == "jeff"

    token = client.cookies.get("gnosis_session")
    assert client.delete("/api/login").status_code == 204
    assert client.get("/api/me").status_code == 401

    # The session is revoked server-side, so replaying the old cookie fails.
    replay = TestClient(app, cookies={"gnosis_session": token})
    assert replay.get("/api/me").status_code == 401


def test_a_forged_cookie_is_not_a_session():
    # The cookie is a random token, not a user id.
    client = TestClient(app, cookies={"gnosis_session": "1"})
    assert client.get("/api/me").status_code == 401

"""Integration tests for the projects routes.

Run from the server project root:
    PYTHONPATH=src uv run pytest src/routes/projects_integration_test.py
"""

import pytest

from main import app
from routes.test_helpers import create_note, create_project, log_in, unique


@pytest.fixture(scope="module")
def logged_in_client():
    return log_in(app, "jeff", "pass")


def test_project_crud(logged_in_client):
    name = unique("Project CRUD")
    project = create_project(logged_in_client, f"  {name}  ")
    project_id = project["id"]
    try:
        # Names are stripped on write.
        assert project["name"] == name
        assert project["note_count"] == 0

        listed = logged_in_client.get("/api/projects").json()
        assert any(item["id"] == project_id for item in listed)

        renamed = logged_in_client.put(
            f"/api/projects/{project_id}", json={"name": f"{name} renamed"}
        )
        assert renamed.status_code == 200
        assert renamed.json()["name"] == f"{name} renamed"
    finally:
        assert logged_in_client.delete(f"/api/projects/{project_id}").status_code == 204


def test_empty_name_rejected(logged_in_client):
    response = logged_in_client.post("/api/projects", json={"name": "   "})
    assert response.status_code == 422


def test_duplicate_name_conflicts_case_insensitively(logged_in_client):
    name = unique("Project Dup")
    project = create_project(logged_in_client, name)
    try:
        duplicate = logged_in_client.post("/api/projects", json={"name": name.upper()})
        assert duplicate.status_code == 409
    finally:
        logged_in_client.delete(f"/api/projects/{project['id']}")


def test_project_with_notes_cannot_be_deleted(logged_in_client):
    project = create_project(logged_in_client, unique("Project Full"))
    note = create_note(logged_in_client, project["id"], unique("Kept Note"))
    try:
        listed = logged_in_client.get("/api/projects").json()
        assert next(p for p in listed if p["id"] == project["id"])["note_count"] == 1

        blocked = logged_in_client.delete(f"/api/projects/{project['id']}")
        assert blocked.status_code == 409
    finally:
        logged_in_client.delete(f"/api/notes/{note['id']}")
        assert (
            logged_in_client.delete(f"/api/projects/{project['id']}").status_code == 204
        )

"""Integration tests for the notes routes: CRUD, title uniqueness, projects,
view tracking, save versions, and per-user isolation.

Runs against the test Postgres database (docker-compose.yml, port 2347)
through the FastAPI app.

Run from the server project root:
    PYTHONPATH=src uv run pytest src/routes/notes_integration_test.py
"""

from concurrent.futures import ThreadPoolExecutor

import pytest

from main import app
from routes.test_helpers import (
    create_note,
    create_project,
    create_user,
    delete_user,
    log_in,
    unique,
)


@pytest.fixture(scope="module")
def logged_in_client():
    return log_in(app, "jeff", "pass")


@pytest.fixture(scope="module")
def project(logged_in_client):
    project = create_project(logged_in_client, unique("Notes Test"))
    yield project
    for note in logged_in_client.get("/api/notes").json():
        if note["project_id"] == project["id"]:
            logged_in_client.delete(f"/api/notes/{note['id']}")
    logged_in_client.delete(f"/api/projects/{project['id']}")


@pytest.fixture(scope="module")
def other_user_client():
    username = unique("other").replace(" ", "-")
    user_id = create_user(username, "other-pass")
    yield log_in(app, username, "other-pass")
    delete_user(user_id)


def test_note_crud(logged_in_client, project):
    title = unique("Note CRUD")
    note = create_note(logged_in_client, project["id"], title, "# Heading\n\nbody")
    note_id = note["id"]

    assert note["title"] == title
    assert note["note"] == "# Heading\n\nbody"
    assert note["project_id"] == project["id"]
    assert note["last_viewed_at"] is None

    fetched = logged_in_client.get(f"/api/notes/{note_id}")
    assert fetched.status_code == 200
    assert fetched.json()["note"] == "# Heading\n\nbody"

    # The list carries summaries: no note text.
    listed = logged_in_client.get("/api/notes").json()
    summary = next(item for item in listed if item["id"] == note_id)
    assert summary["title"] == title
    assert "note" not in summary

    updated = logged_in_client.put(
        f"/api/notes/{note_id}",
        json={
            "title": f"  {title} 2  ",
            "note": "new",
            "project_id": project["id"],
            "version": note["version"],
        },
    )
    assert updated.status_code == 200
    # Titles are stripped on write.
    assert updated.json()["title"] == f"{title} 2"
    assert updated.json()["note"] == "new"
    assert updated.json()["updated_at"] is not None

    assert logged_in_client.delete(f"/api/notes/{note_id}").status_code == 204
    assert logged_in_client.get(f"/api/notes/{note_id}").status_code == 404


def test_create_note_without_text(logged_in_client, project):
    response = logged_in_client.post(
        "/api/notes", json={"title": unique("Title Only"), "project_id": project["id"]}
    )
    assert response.status_code == 201
    assert response.json()["note"] == ""


@pytest.mark.parametrize("title", ["   ", "a [bracket", "pipe | title", "x" * 257])
def test_invalid_title_rejected(logged_in_client, project, title):
    response = logged_in_client.post(
        "/api/notes", json={"title": title, "note": "", "project_id": project["id"]}
    )
    assert response.status_code == 422


def test_duplicate_title_conflicts_case_insensitively(logged_in_client, project):
    title = unique("Dup Title")
    create_note(logged_in_client, project["id"], title)
    other = create_note(logged_in_client, project["id"], unique("Dup Other"))

    duplicate = logged_in_client.post(
        "/api/notes",
        json={"title": title.upper(), "note": "", "project_id": project["id"]},
    )
    assert duplicate.status_code == 409
    assert "already exists" in duplicate.json()["detail"]

    renamed = logged_in_client.put(
        f"/api/notes/{other['id']}",
        json={
            "title": title.lower(),
            "note": "",
            "project_id": project["id"],
            "version": other["version"],
        },
    )
    assert renamed.status_code == 409


def test_title_is_unique_across_the_users_projects(logged_in_client, project):
    title = unique("Cross Project")
    create_note(logged_in_client, project["id"], title)
    second = create_project(logged_in_client, unique("Notes Test B"))
    try:
        duplicate = logged_in_client.post(
            "/api/notes", json={"title": title, "note": "", "project_id": second["id"]}
        )
        assert duplicate.status_code == 409
    finally:
        logged_in_client.delete(f"/api/projects/{second['id']}")


def test_note_can_keep_its_title_and_change_case(logged_in_client, project):
    title = unique("Same Title")
    note = create_note(logged_in_client, project["id"], title)
    updated = logged_in_client.put(
        f"/api/notes/{note['id']}",
        json={
            "title": title.upper(),
            "note": "edited",
            "project_id": project["id"],
            "version": note["version"],
        },
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == title.upper()


def test_move_note_to_another_project(logged_in_client, project):
    note = create_note(logged_in_client, project["id"], unique("Mover"))
    target = create_project(logged_in_client, unique("Notes Test Target"))
    try:
        moved = logged_in_client.put(
            f"/api/notes/{note['id']}",
            json={
                "title": note["title"],
                "note": "",
                "project_id": target["id"],
                "version": note["version"],
            },
        )
        assert moved.status_code == 200
        assert moved.json()["project_id"] == target["id"]
    finally:
        logged_in_client.delete(f"/api/notes/{note['id']}")
        logged_in_client.delete(f"/api/projects/{target['id']}")


def test_note_requires_an_existing_project(logged_in_client):
    response = logged_in_client.post(
        "/api/notes", json={"title": unique("No Project"), "project_id": 2147483647}
    )
    assert response.status_code == 404


def test_viewing_a_note_does_not_modify_it(logged_in_client, project):
    note = create_note(logged_in_client, project["id"], unique("Viewed"))
    assert note["updated_at"] is None

    assert logged_in_client.post(f"/api/notes/{note['id']}/views").status_code == 204

    viewed = logged_in_client.get(f"/api/notes/{note['id']}").json()
    assert viewed["last_viewed_at"] is not None
    # A view is not an edit.
    assert viewed["updated_at"] is None
    assert viewed["version"] == note["version"]


def test_new_note_has_a_version(logged_in_client, project):
    note = create_note(logged_in_client, project["id"], unique("Versioned"))
    assert note["version"] == 1

    fetched = logged_in_client.get(f"/api/notes/{note['id']}").json()
    assert fetched["version"] == 1


def test_every_save_changes_the_version(logged_in_client, project):
    note = create_note(logged_in_client, project["id"], unique("Saved"), "one")
    body = {"title": note["title"], "note": "two", "project_id": project["id"]}

    saved = logged_in_client.put(
        f"/api/notes/{note['id']}", json={**body, "version": note["version"]}
    )
    assert saved.status_code == 200
    assert saved.json()["version"] != note["version"]

    # A save that changes nothing is still a save.
    saved_again = logged_in_client.put(
        f"/api/notes/{note['id']}", json={**body, "version": saved.json()["version"]}
    )
    assert saved_again.status_code == 200
    assert saved_again.json()["version"] not in (
        note["version"],
        saved.json()["version"],
    )
    fetched = logged_in_client.get(f"/api/notes/{note['id']}").json()
    assert fetched["version"] == saved_again.json()["version"]


def test_save_based_on_an_old_version_is_rejected(logged_in_client, project):
    stem = unique("stale").replace(" ", "-")
    note = create_note(
        logged_in_client, project["id"], unique("Stale"), f"first #{stem}-kept"
    )
    note_url = f"/api/notes/{note['id']}"
    current = logged_in_client.put(
        note_url,
        json={
            "title": note["title"],
            "note": f"second #{stem}-kept",
            "project_id": project["id"],
            "version": note["version"],
        },
    ).json()

    # A second save from the version the first one was based on.
    stale = logged_in_client.put(
        note_url,
        json={
            "title": unique("Stale Renamed"),
            "note": f"third #{stem}-lost",
            "project_id": project["id"],
            "version": note["version"],
        },
    )
    assert stale.status_code == 409
    assert "changed" in stale.json()["detail"]

    # The note is exactly as the first save left it.
    assert logged_in_client.get(note_url).json() == current
    assert current["note"] == f"second #{stem}-kept"
    assert current["tags"] == [f"{stem}-kept"]

    # Saving again from the current version works.
    retried = logged_in_client.put(
        note_url,
        json={
            "title": note["title"],
            "note": "fourth",
            "project_id": project["id"],
            "version": current["version"],
        },
    )
    assert retried.status_code == 200
    assert retried.json()["note"] == "fourth"


def test_of_simultaneous_saves_from_one_version_exactly_one_wins(
    logged_in_client, project
):
    note = create_note(logged_in_client, project["id"], unique("Raced"), "start")

    def save(n: int) -> int:
        return logged_in_client.put(
            f"/api/notes/{note['id']}",
            json={
                "title": note["title"],
                "note": f"save {n}",
                "project_id": project["id"],
                "version": note["version"],
            },
        ).status_code

    with ThreadPoolExecutor(max_workers=8) as pool:
        statuses = sorted(pool.map(save, range(8)))

    assert statuses == [200] + [409] * 7


def test_save_without_a_version_is_rejected(logged_in_client, project):
    note = create_note(logged_in_client, project["id"], unique("Unversioned"), "one")
    saved = logged_in_client.put(
        f"/api/notes/{note['id']}",
        json={"title": note["title"], "note": "two", "project_id": project["id"]},
    )
    assert saved.status_code == 422
    assert logged_in_client.get(f"/api/notes/{note['id']}").json() == note


def test_notes_list_is_in_case_insensitive_title_order(logged_in_client, project):
    stem = unique("Order")
    for title in (f"{stem} b", f"{stem} A", f"{stem} c", f"{stem} B2"):
        create_note(logged_in_client, project["id"], title)
    titles = [
        note["title"]
        for note in logged_in_client.get("/api/notes").json()
        if note["title"].startswith(stem)
    ]
    assert titles == [f"{stem} A", f"{stem} b", f"{stem} B2", f"{stem} c"]


def test_users_cannot_see_or_touch_each_others_notes(
    logged_in_client, project, other_user_client
):
    title = unique("Private")
    note = create_note(logged_in_client, project["id"], title, "secret #private-tag")
    note_url = f"/api/notes/{note['id']}"

    # Invisible in every listing.
    assert other_user_client.get("/api/notes").json() == []
    assert other_user_client.get("/api/projects").json() == []
    assert other_user_client.get("/api/tags").json() == []

    # Reads and writes answer 404, exactly as for a note that does not exist.
    assert other_user_client.get(note_url).status_code == 404
    assert other_user_client.post(f"{note_url}/views").status_code == 404
    assert other_user_client.delete(note_url).status_code == 404
    assert (
        other_user_client.put(
            note_url,
            json={
                "title": "hijacked",
                "note": "",
                "project_id": project["id"],
                "version": note["version"],
            },
        ).status_code
        == 404
    )

    # Another user's project is not a valid target either.
    assert (
        other_user_client.post(
            "/api/notes", json={"title": "intruder", "project_id": project["id"]}
        ).status_code
        == 404
    )
    assert (
        other_user_client.put(
            f"/api/projects/{project['id']}", json={"name": "hijacked"}
        ).status_code
        == 404
    )
    assert other_user_client.delete(f"/api/projects/{project['id']}").status_code == 404

    # Title uniqueness is per user: the other user may reuse the title, and
    # doing so reveals nothing about the first user's notes.
    own_project = create_project(other_user_client, "Mine")
    own = create_note(other_user_client, own_project["id"], title)
    assert own["title"] == title

    # The first user's note is untouched.
    assert logged_in_client.get(note_url).json()["note"] == "secret #private-tag"

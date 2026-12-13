"""Integration tests for tags: parsing from note text, the note → tag
association, and the tags route.

Run from the server project root:
    PYTHONPATH=src uv run pytest src/routes/tags_integration_test.py
"""

import pytest

from main import app
from notes.NoteService import NoteService
from routes.test_helpers import create_note, create_project, log_in, unique


@pytest.fixture(scope="module")
def logged_in_client():
    return log_in(app, "jeff", "pass")


@pytest.fixture(scope="module")
def project(logged_in_client):
    project = create_project(logged_in_client, unique("Tags Test"))
    yield project
    for note in logged_in_client.get("/api/notes").json():
        if note["project_id"] == project["id"]:
            logged_in_client.delete(f"/api/notes/{note['id']}")
    logged_in_client.delete(f"/api/projects/{project['id']}")


def _tags(client, **params) -> dict[str, int]:
    response = client.get("/api/tags", params=params)
    assert response.status_code == 200
    return {item["tag"]: item["note_count"] for item in response.json()}


def test_parse_tags():
    assert NoteService.parse_tags("no tags here") == []
    assert NoteService.parse_tags("#one then #two") == ["one", "two"]
    # Nested tags, hyphens, underscores, and non-ASCII letters.
    assert NoteService.parse_tags("#inbox/to-read #snake_case #café") == [
        "inbox/to-read",
        "snake_case",
        "café",
    ]
    # Case-insensitive de-dup keeps the first-seen casing.
    assert NoteService.parse_tags("#Guard and #guard") == ["Guard"]
    # A tag needs at least one non-numeric character.
    assert NoteService.parse_tags("#1984 #y1984 #2024/01") == ["y1984"]
    # '#' must start the text or follow whitespace.
    assert NoteService.parse_tags("foo#bar https://x.test/page#section") == []
    assert NoteService.parse_tags("[link](#anchor)") == []
    # Headings are not tags, but a heading may contain one.
    assert NoteService.parse_tags("# Heading\n## Another #real") == ["real"]
    # A trailing slash or punctuation ends the tag.
    assert NoteService.parse_tags("#parent/ and #done.") == ["parent", "done"]


def test_parse_tags_ignores_code():
    text = (
        "#before\n"
        "```python\n"
        "#not-a-tag\n"
        "x = 1  #neither\n"
        "```\n"
        "inline `#nope` code and ``#also `nope` ``\n"
        "~~~\n"
        "#tilde-fenced\n"
        "~~~\n"
        "#after\n"
    )
    assert NoteService.parse_tags(text) == ["before", "after"]
    # An unclosed fence runs to the end of the text.
    assert NoteService.parse_tags("#a\n```\n#b\n") == ["a"]


def test_note_tags_follow_the_text(logged_in_client, project):
    stem = unique("t").replace(" ", "-")
    note = create_note(
        logged_in_client,
        project["id"],
        unique("Tagged"),
        f"#{stem}-one and #{stem}-two/child",
    )
    assert note["tags"] == [f"{stem}-one", f"{stem}-two/child"]

    listed = logged_in_client.get("/api/notes").json()
    summary = next(item for item in listed if item["id"] == note["id"])
    assert summary["tags"] == [f"{stem}-one", f"{stem}-two/child"]

    tags = _tags(logged_in_client)
    assert tags[f"{stem}-one"] == 1
    assert tags[f"{stem}-two/child"] == 1

    # Removing a tag from the text removes it from the note — and, as no other
    # note uses it, from the tag list.
    updated = logged_in_client.put(
        f"/api/notes/{note['id']}",
        json={
            "title": note["title"],
            "note": f"only #{stem}-one now",
            "project_id": project["id"],
            "version": note["version"],
        },
    )
    assert updated.json()["tags"] == [f"{stem}-one"]
    assert f"{stem}-two/child" not in _tags(logged_in_client)

    # Deleting the last note carrying a tag removes the tag too.
    logged_in_client.delete(f"/api/notes/{note['id']}")
    assert f"{stem}-one" not in _tags(logged_in_client)


def test_tags_are_case_insensitive_and_counted_per_note(logged_in_client, project):
    stem = unique("c").replace(" ", "-")
    create_note(logged_in_client, project["id"], unique("Case A"), f"#{stem}-Mixed")
    create_note(
        logged_in_client,
        project["id"],
        unique("Case B"),
        f"#{stem}-mixed twice #{stem}-MIXED",
    )
    tags = _tags(logged_in_client)
    # One tag, in its first-seen casing, counted once per note.
    assert tags[f"{stem}-Mixed"] == 2
    assert f"{stem}-mixed" not in tags


def test_tags_can_be_searched_and_scoped_to_a_project(logged_in_client, project):
    stem = unique("s").replace(" ", "-")
    other_project = create_project(logged_in_client, unique("Tags Test Other"))
    other_note = create_note(
        logged_in_client, other_project["id"], unique("Elsewhere"), f"#{stem}-shared"
    )
    create_note(
        logged_in_client,
        project["id"],
        unique("Here"),
        f"#{stem}-shared #{stem}-local",
    )
    try:
        assert _tags(logged_in_client, q=f"{stem}-SHARED") == {f"{stem}-shared": 2}
        # A leading '#' in the search text is ignored.
        assert _tags(logged_in_client, q=f"#{stem}-loc") == {f"{stem}-local": 1}

        scoped = _tags(logged_in_client, project_id=other_project["id"])
        assert scoped[f"{stem}-shared"] == 1
        assert f"{stem}-local" not in scoped
    finally:
        logged_in_client.delete(f"/api/notes/{other_note['id']}")
        logged_in_client.delete(f"/api/projects/{other_project['id']}")

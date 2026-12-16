"""Integration tests for todo items: parsing #todo lines from note text, and
keeping gnosis.todo_items up to date on every note save.

Run from the server project root:
    PYTHONPATH=src uv run pytest src/notes/todo_items_integration_test.py
"""

from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import select

from db.connection_manager import get_gnosis_session
from main import app
from models.gnosis_model import TodoItemModel
from notes.NoteService import NoteService
from routes.test_helpers import (
    create_note,
    create_project,
    create_user,
    delete_user,
    log_in,
    unique,
)


@pytest.fixture
def username():
    return unique("todo").replace(" ", "-")


@pytest.fixture
def user_id(username):
    user_id = create_user(username, "pass")
    yield user_id
    delete_user(user_id)


@pytest.fixture
def client(username, user_id):
    return log_in(app, username, "pass")


@pytest.fixture
def project_id(client):
    return create_project(client, "Todos")["id"]


def save(client, note: dict, /, **changes) -> dict:
    """Save the note with the changes; returns it as saved."""
    body = {key: note[key] for key in ("title", "note", "project_id", "version")}
    response = client.put(f"/api/notes/{note['id']}", json={**body, **changes})
    assert response.status_code == 200
    return response.json()


def items_of(note: dict) -> list[TodoItemModel]:
    """The note's todo items, by line."""
    with get_gnosis_session() as session:
        return list(
            session.scalars(
                select(TodoItemModel)
                .where(TodoItemModel.note_id == note["id"])
                .order_by(TodoItemModel.line_number)
            )
        )


def manual_order(project_id: int) -> list[str]:
    with get_gnosis_session() as session:
        return list(
            session.scalars(
                select(TodoItemModel.title)
                .where(TodoItemModel.project_id == project_id)
                .order_by(TodoItemModel.position)
            )
        )


def parse(text: str) -> list[tuple[int, str]]:
    return [
        (line.line_number, line.title) for line in NoteService.parse_todo_lines(text)
    ]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", []),
        ("#todo buy milk", [(1, "buy milk")]),
        ("# Plan\n\n#todo one\ntext\n#todo two\n", [(3, "one"), (5, "two")]),
        # Leading spaces, and spaces around the title.
        ("      #todo   buy milk  ", [(1, "buy milk")]),
        ("#todo one\r\n#todo two\r\n", [(1, "one"), (2, "two")]),
        ("#todo same\n#todo same", [(1, "same"), (2, "same")]),
        # The title is kept as written.
        (
            "#todo Read [[My Note|it]] #inbox/to-read **now** `#todo x`",
            [(1, "Read [[My Note|it]] #inbox/to-read **now** `#todo x`")],
        ),
        ("#todo #todo twice", [(1, "#todo twice")]),
    ],
)
def test_parse_todo_lines(text, expected):
    assert parse(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "#TODO shout",
        "#Todo capital",
        "#todo/urgent nested",
        "#todos plural",
        "#todo-later hyphen",
        "##todo two hashes",
        "# todo heading",
        "- #todo buy milk",
        "## #todo plan",
        "buy milk #todo",
        "`code` #todo after code",
        "#todo",
        "#todo   ",
        "#todo\nnext line is not the title",
    ],
)
def test_lines_that_define_no_item(text):
    assert parse(text) == []


def test_todo_lines_in_code_define_no_item():
    text = (
        "```\n#todo fenced\n```\n"
        "#todo real\n"
        "~~~python\n#todo tildes\n~~~\n"
        "a span `over\n#todo two lines` ends\n"
        "#todo also real\n"
        "```\n#todo in an unclosed fence"
    )
    assert parse(text) == [(4, "real"), (10, "also real")]


def test_todo_is_stored_as_an_ordinary_tag(client, project_id):
    note = create_note(client, project_id, "Tagged", "#todo read #inbox")
    assert note["tags"] == ["inbox", "todo"]
    listed = client.get("/api/tags").json()
    assert {tag["tag"] for tag in listed} == {"inbox", "todo"}


def test_creating_a_note_stores_its_items(client, project_id, user_id):
    note = create_note(client, project_id, "New", "intro\n#todo one\n\n#todo two")
    items = items_of(note)
    assert [(item.line_number, item.title) for item in items] == [
        (2, "one"),
        (4, "two"),
    ]
    assert {item.project_id for item in items} == {project_id}
    assert {item.user_id for item in items} == {user_id}
    assert manual_order(project_id) == ["one", "two"]


def test_a_matched_item_is_kept_and_its_line_refreshed(client, project_id):
    note = create_note(client, project_id, "Kept", "#todo one\n#todo two")
    one, two = items_of(note)

    # The lines change places, below a new one.
    note = save(client, note, note="#todo zero\n#todo two\n\n#todo one")
    zero, two_after, one_after = items_of(note)

    assert zero.id not in (one.id, two.id)
    for before, after, line_number in ((one, one_after, 4), (two, two_after, 2)):
        assert after.id == before.id
        assert after.created_at == before.created_at
        assert after.position == before.position
        assert after.line_number == line_number
    # The new item is last, though its line is first.
    assert manual_order(project_id) == ["one", "two", "zero"]


def test_a_save_that_leaves_an_item_alone_does_not_update_it(client, project_id):
    note = create_note(client, project_id, "Untouched", "#todo one")
    note = save(client, note, note="#todo one\nmore")
    assert items_of(note)[0].updated_at is None


def test_a_changed_title_is_a_new_item(client, project_id):
    note = create_note(client, project_id, "Changed", "#todo milk\n#todo bread")
    milk, bread = items_of(note)
    note = save(client, note, note="#todo Milk\n#todo bread")
    changed, bread_after = items_of(note)
    assert changed.id != milk.id
    assert bread_after.id == bread.id
    assert manual_order(project_id) == ["bread", "Milk"]


def test_an_item_without_a_line_is_deleted(client, project_id):
    note = create_note(client, project_id, "Removed", "#todo one\n#todo two")
    _, two = items_of(note)
    note = save(client, note, note="#todo two")
    assert [item.id for item in items_of(note)] == [two.id]
    note = save(client, note, note="")
    assert items_of(note) == []


def test_equal_titles_are_matched_in_order_of_appearance(client, project_id):
    note = create_note(client, project_id, "Twins", "#todo same\n#todo same")
    first, second = items_of(note)
    assert first.id != second.id

    note = save(client, note, note="text\n#todo same\n#todo same\n#todo same")
    items = items_of(note)
    assert [item.id for item in items[:2]] == [first.id, second.id]
    assert len(items) == 3

    note = save(client, note, note="#todo same")
    assert [item.id for item in items_of(note)] == [first.id]


def test_new_items_join_the_end_of_the_projects_order(client, project_id):
    first = create_note(client, project_id, "First", "#todo a")
    create_note(client, project_id, "Second", "#todo b")
    save(client, first, note="#todo c\n#todo a")
    assert manual_order(project_id) == ["a", "b", "c"]


def test_moving_a_note_moves_its_items_to_the_end(client, project_id):
    target_id = create_project(client, "Target")["id"]
    create_note(client, target_id, "Already there", "#todo x\n#todo y\n#todo z")
    note = create_note(client, project_id, "Mover", "#todo one\n#todo two")
    stays = create_note(client, project_id, "Stays", "#todo stays")
    one, two = items_of(note)

    # Moved and edited in one save. The items keep the order they had, which is
    # not the order of their lines.
    note = save(
        client,
        note,
        project_id=target_id,
        note="#todo new\n#todo two\n#todo one",
    )
    new, two_after, one_after = items_of(note)
    assert (one_after.id, two_after.id) == (one.id, two.id)
    assert one_after.created_at == one.created_at
    assert new.project_id == one_after.project_id == target_id
    assert manual_order(target_id) == ["x", "y", "z", "one", "two", "new"]
    assert manual_order(project_id) == ["stays"]

    # The project left behind can be deleted once its notes are gone.
    assert client.delete(f"/api/notes/{stays['id']}").status_code == 204
    assert client.delete(f"/api/projects/{project_id}").status_code == 204


def test_deleting_a_note_deletes_its_items(client, project_id):
    note = create_note(client, project_id, "Deleted", "#todo one")
    assert client.delete(f"/api/notes/{note['id']}").status_code == 204
    assert items_of(note) == []


def test_a_rejected_save_leaves_the_items_alone(client, project_id):
    note = create_note(client, project_id, "Stale", "#todo one")
    create_note(client, project_id, "Taken")
    save(client, note, note="#todo two")
    body = {"note": "#todo three", "project_id": project_id}

    stale = client.put(
        f"/api/notes/{note['id']}",
        json={**body, "title": "Stale", "version": note["version"]},
    )
    assert stale.status_code == 409
    duplicate = client.put(
        f"/api/notes/{note['id']}",
        json={**body, "title": "Taken", "version": note["version"] + 1},
    )
    assert duplicate.status_code == 409
    assert [item.title for item in items_of(note)] == ["two"]


def test_simultaneous_saves_get_different_positions(client, project_id):
    def create(n: int) -> None:
        create_note(client, project_id, f"Raced {n}", f"#todo {n}a\n#todo {n}b")

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(create, range(8)))

    with get_gnosis_session() as session:
        positions = session.scalars(
            select(TodoItemModel.position).where(TodoItemModel.project_id == project_id)
        ).all()
    assert len(positions) == 16
    assert len(set(positions)) == 16

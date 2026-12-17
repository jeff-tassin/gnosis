"""Integration tests for the todo items routes: listing a project's items in
its manual order, and moving an item within that order.

Run from the server project root:
    PYTHONPATH=src uv run pytest src/routes/todo_items_integration_test.py
"""

import math

import pytest
from sqlalchemy import select, update

from db.connection_manager import get_gnosis_session
from main import app
from models.gnosis_model import TodoItemModel
from routes.test_helpers import (
    create_note,
    create_project,
    create_user,
    delete_user,
    log_in,
    unique,
)


def _new_user():
    username = unique("todo-route").replace(" ", "-")
    user_id = create_user(username, "pass")
    return user_id, log_in(app, username, "pass")


@pytest.fixture
def client():
    user_id, client = _new_user()
    yield client
    delete_user(user_id)


@pytest.fixture
def other_client():
    user_id, client = _new_user()
    yield client
    delete_user(user_id)


@pytest.fixture
def project_id(client):
    return create_project(client, "Todos")["id"]


def todo_items(client, project_id: int) -> list[dict]:
    response = client.get("/api/todo-items", params={"project_id": project_id})
    assert response.status_code == 200
    return response.json()


def titles(items: list[dict]) -> list[str]:
    return [item["title"] for item in items]


def move(client, item_id: int, after_id: int | None):
    return client.post(f"/api/todo-items/{item_id}/move", json={"after_id": after_id})


def stored_rows(project_id: int) -> dict[int, tuple[float, object]]:
    """Each item's position and updated_at, by id."""
    with get_gnosis_session() as session:
        return {
            item.id: (item.position, item.updated_at)
            for item in session.scalars(
                select(TodoItemModel).where(TodoItemModel.project_id == project_id)
            )
        }


def by_title(items: list[dict]) -> dict[str, dict]:
    return {item["title"]: item for item in items}


@pytest.fixture
def abcd(client, project_id) -> dict[str, dict]:
    """Four items, a to d, in that manual order."""
    create_note(client, project_id, unique("First"), "#todo a\n#todo b")
    create_note(client, project_id, unique("Second"), "#todo c\n\n#todo d")
    return by_title(todo_items(client, project_id))


def test_lists_the_projects_items_in_manual_order(client, project_id):
    first = create_note(client, project_id, unique("First"), "#todo b [[x]]\n#todo a")
    second = create_note(client, project_id, unique("Second"), "text\n#todo c")
    other_project = create_project(client, "Elsewhere")["id"]
    create_note(client, other_project, unique("Other"), "#todo elsewhere")

    items = todo_items(client, project_id)

    assert titles(items) == ["b [[x]]", "a", "c"]
    c = items[2]
    assert c["note_id"] == second["id"]
    assert c["note_title"] == second["title"]
    assert c["project_id"] == project_id
    assert c["line_number"] == 2
    assert c["created_at"]
    assert items[0]["note_title"] == first["title"]
    positions = [item["position"] for item in items]
    assert positions == sorted(positions)
    assert titles(todo_items(client, other_project)) == ["elsewhere"]


def test_a_project_without_items_lists_none(client, project_id):
    create_note(client, project_id, unique("Plain"), "no todos")
    assert todo_items(client, project_id) == []


def test_listing_needs_a_project_of_ones_own(client, other_client, project_id):
    assert client.get("/api/todo-items").status_code == 422
    other_project = create_project(other_client, "Theirs")["id"]
    create_note(other_client, other_project, unique("Theirs"), "#todo secret")
    for project in (other_project, 2_000_000_000):
        response = client.get("/api/todo-items", params={"project_id": project})
        assert response.status_code == 404


def test_move_first(client, project_id, abcd):
    response = move(client, abcd["c"]["id"], None)
    assert response.status_code == 200
    assert titles(response.json()) == ["c", "a", "b", "d"]
    assert titles(todo_items(client, project_id)) == ["c", "a", "b", "d"]


def test_move_between_two_items(client, project_id, abcd):
    response = move(client, abcd["d"]["id"], abcd["a"]["id"])
    assert response.status_code == 200
    assert titles(response.json()) == ["a", "d", "b", "c"]


def test_move_last(client, project_id, abcd):
    response = move(client, abcd["a"]["id"], abcd["d"]["id"])
    assert response.status_code == 200
    assert titles(response.json()) == ["b", "c", "d", "a"]


def test_move_rewrites_only_the_moved_row(client, project_id, abcd):
    before = stored_rows(project_id)
    moved = abcd["d"]["id"]

    assert move(client, moved, abcd["a"]["id"]).status_code == 200

    after = stored_rows(project_id)
    assert after[moved][0] != before[moved][0]
    assert after[moved][1] is not None
    for item_id in before.keys() - {moved}:
        assert after[item_id] == before[item_id]


def test_moving_to_its_own_place_changes_nothing(client, project_id, abcd):
    before = stored_rows(project_id)
    assert move(client, abcd["b"]["id"], abcd["a"]["id"]).status_code == 200
    assert move(client, abcd["a"]["id"], None).status_code == 200
    assert stored_rows(project_id) == before


def test_the_only_item_can_be_moved_first(client, project_id):
    create_note(client, project_id, unique("Single"), "#todo alone")
    [item] = todo_items(client, project_id)
    response = move(client, item["id"], None)
    assert response.status_code == 200
    assert response.json()[0]["position"] == item["position"]


def test_repeated_moves_keep_working_when_positions_run_out(client, project_id, abcd):
    # Each move into the same gap halves it; a float runs out after ~50.
    for _ in range(80):
        response = move(client, abcd["c"]["id"], abcd["a"]["id"])
        assert titles(response.json()) == ["a", "c", "b", "d"]
        response = move(client, abcd["d"]["id"], abcd["a"]["id"])
        assert titles(response.json()) == ["a", "d", "c", "b"]
        response = move(client, abcd["c"]["id"], abcd["b"]["id"])
        assert titles(response.json()) == ["a", "d", "b", "c"]
        response = move(client, abcd["b"]["id"], abcd["c"]["id"])
        assert titles(response.json()) == ["a", "d", "c", "b"]
        response = move(client, abcd["b"]["id"], abcd["a"]["id"])
        assert titles(response.json()) == ["a", "b", "d", "c"]


def test_no_room_between_neighbors_renumbers_the_project(client, project_id, abcd):
    # a and b are adjacent floats: nothing fits between them.
    with get_gnosis_session() as session:
        for title, position in (
            ("a", 1.0),
            ("b", math.nextafter(1.0, 2.0)),
            ("c", 3.0),
            ("d", 4.0),
        ):
            session.execute(
                update(TodoItemModel)
                .where(TodoItemModel.id == abcd[title]["id"])
                .values(position=position)
            )
        session.commit()
    before = stored_rows(project_id)

    response = move(client, abcd["d"]["id"], abcd["a"]["id"])

    assert response.status_code == 200
    items = response.json()
    assert titles(items) == ["a", "d", "b", "c"]
    assert [item["position"] for item in items] == [1, 2, 3, 4]
    # a already had position 1, so its row was not written.
    a = abcd["a"]["id"]
    assert stored_rows(project_id)[a] == before[a]


def test_new_items_still_join_the_end_after_moves(client, project_id, abcd):
    move(client, abcd["d"]["id"], None)
    create_note(client, project_id, unique("Later"), "#todo e")
    assert titles(todo_items(client, project_id)) == ["d", "a", "b", "c", "e"]


def test_cannot_move_after_itself(client, project_id, abcd):
    response = move(client, abcd["a"]["id"], abcd["a"]["id"])
    assert response.status_code == 422


def test_cannot_move_after_an_item_of_another_project(client, project_id, abcd):
    other_project = create_project(client, "Elsewhere")["id"]
    create_note(client, other_project, unique("Other"), "#todo elsewhere")
    [elsewhere] = todo_items(client, other_project)
    response = move(client, abcd["a"]["id"], elsewhere["id"])
    assert response.status_code == 422


def test_after_id_is_required(client, project_id, abcd):
    response = client.post(f"/api/todo-items/{abcd['a']['id']}/move", json={})
    assert response.status_code == 422


def test_another_users_items_answer_404(client, other_client, project_id, abcd):
    their_project = create_project(other_client, "Theirs")["id"]
    create_note(other_client, their_project, unique("Theirs"), "#todo x\n#todo y")
    x, y = todo_items(other_client, their_project)
    before = stored_rows(their_project)

    # Their item moved, mine placed after theirs, theirs after mine.
    assert move(client, y["id"], None).status_code == 404
    assert move(client, abcd["a"]["id"], x["id"]).status_code == 404
    assert move(client, x["id"], abcd["a"]["id"]).status_code == 404
    assert move(client, 2_000_000_000, None).status_code == 404

    assert stored_rows(their_project) == before
    assert titles(todo_items(client, project_id)) == ["a", "b", "c", "d"]

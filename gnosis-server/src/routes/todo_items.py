from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import literal, select, tuple_
from sqlalchemy.orm import Session

from auth.auth_utils import CurrentUser, get_owned
from db.connection_manager import gnosis_session_generator
from models.gnosis_model import NoteModel, ProjectModel, TodoItemModel, UserModel
from notes.NoteService import NoteService
from routes.api_schemas import TodoItemMove, TodoItemResponse

router = APIRouter(prefix="/todo-items", tags=["todo items"])

# The manual order: position, with id breaking ties.
_MANUAL_ORDER = (TodoItemModel.position, TodoItemModel.id)


def _list(session: Session, user: UserModel, project_id: int) -> list[TodoItemResponse]:
    stmt = (
        select(TodoItemModel, NoteModel.title)
        .join(NoteModel, NoteModel.id == TodoItemModel.note_id)
        .where(TodoItemModel.user_id == user.id, TodoItemModel.project_id == project_id)
        .order_by(*_MANUAL_ORDER)
    )
    responses: list[TodoItemResponse] = []
    for item, note_title in session.execute(stmt):
        response = TodoItemResponse.model_validate(item)
        response.note_title = note_title
        responses.append(response)
    return responses


def _position_between(low: float | None, high: float) -> float | None:
    """A position after low (None: no neighbor before) and before high, or
    None when no float lies strictly between them."""
    if low is None:
        position = high - 1
    else:
        position = (low + high) / 2
    if (low is not None and position <= low) or position >= high:
        return None
    return position


def _renumber(
    session: Session, item: TodoItemModel, after: TodoItemModel | None
) -> None:
    """Give the project's items the positions 1, 2, 3... with the item placed
    directly after `after` (first if None). Rows whose position stays the same
    are not written."""
    others = list(
        session.scalars(
            select(TodoItemModel)
            .where(
                TodoItemModel.project_id == item.project_id,
                TodoItemModel.id != item.id,
            )
            .order_by(*_MANUAL_ORDER)
        )
    )
    index = 0 if after is None else others.index(after) + 1
    ordered = [*others[:index], item, *others[index:]]
    for number, each in enumerate(ordered, start=1):
        if each.position != number:
            each.position = number


@router.get("", response_model=list[TodoItemResponse])
def list_todo_items(
    user: CurrentUser,
    project_id: int = Query(description="The project whose todo items to list"),
    session: Session = Depends(gnosis_session_generator),
) -> list[TodoItemResponse]:
    """The project's todo items in its manual order."""
    project = get_owned(
        session, ProjectModel, project_id, user, detail="Project not found"
    )
    return _list(session, user, project.id)


@router.post("/{item_id}/move", response_model=list[TodoItemResponse])
def move_todo_item(
    payload: TodoItemMove,
    user: CurrentUser,
    item_id: int = Path(description="The id of the todo item to move"),
    session: Session = Depends(gnosis_session_generator),
) -> list[TodoItemResponse]:
    """Move the item in its project's manual order, directly after another
    item of the project, or first. Returns the project's todo items in their
    new order.

    The item gets a position between its new neighbors', so a move normally
    rewrites only its own row. Only when no position is left between them are
    the project's positions renumbered."""
    item = get_owned(
        session, TodoItemModel, item_id, user, detail="Todo item not found"
    )
    NoteService.lock_manual_order(session, item.project_id)
    # Re-read under the lock: a save may have changed positions meanwhile.
    session.refresh(item)

    after: TodoItemModel | None = None
    if payload.after_id is not None:
        after = get_owned(
            session, TodoItemModel, payload.after_id, user, detail="Todo item not found"
        )
        session.refresh(after)
        if after.id == item.id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="A todo item cannot be moved after itself",
            )
        if after.project_id != item.project_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="The todo items are in different projects",
            )

    next_position_stmt = select(TodoItemModel.position).where(
        TodoItemModel.project_id == item.project_id, TodoItemModel.id != item.id
    )
    if after is not None:
        next_position_stmt = next_position_stmt.where(
            tuple_(*_MANUAL_ORDER) > tuple_(literal(after.position), literal(after.id))
        )
    next_position = session.scalar(next_position_stmt.order_by(*_MANUAL_ORDER).limit(1))

    if next_position is None:
        # The new place is the end of the order (or the item is the project's
        # only one, and stays where it is).
        position = item.position if after is None else after.position + 1
    else:
        position = _position_between(
            None if after is None else after.position, next_position
        )
    if position is None or (after is not None and position <= after.position):
        _renumber(session, item, after)
    elif item.position != position:
        item.position = position
    session.commit()
    return _list(session, user, item.project_id)

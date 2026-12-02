from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from auth.auth_utils import CurrentUser
from db.connection_manager import gnosis_session_generator
from models.gnosis_model import NoteModel, NoteTagModel, TagModel
from routes.api_schemas import TagResponse

router = APIRouter(prefix="/tags", tags=["tags"])


@router.get("", response_model=list[TagResponse])
def list_tags(
    user: CurrentUser,
    project_id: int | None = Query(
        default=None, description="Only count notes in this project"
    ),
    q: str | None = Query(
        default=None, description="Only tags containing this text (case-insensitive)"
    ),
    session: Session = Depends(gnosis_session_generator),
) -> list[TagResponse]:
    """The user's tags in use, alphabetical, each with the number of notes
    carrying it. Scoping by project_id drops tags no note in that project
    uses."""
    stmt = (
        select(TagModel.tag, func.count(NoteModel.id))
        .join(NoteTagModel, NoteTagModel.tag_id == TagModel.id)
        .join(NoteModel, NoteModel.id == NoteTagModel.note_id)
        .where(TagModel.user_id == user.id, NoteModel.user_id == user.id)
        .group_by(TagModel.id)
        .order_by(func.lower(TagModel.tag))
    )
    if project_id is not None:
        stmt = stmt.where(NoteModel.project_id == project_id)
    if q is not None and q.strip().lstrip("#"):
        needle = q.strip().lstrip("#").lower()
        stmt = stmt.where(func.strpos(func.lower(TagModel.tag), needle) > 0)
    return [
        TagResponse(tag=tag, note_count=count) for tag, count in session.execute(stmt)
    ]

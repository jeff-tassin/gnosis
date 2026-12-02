from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from auth.auth_utils import CurrentUser, get_owned
from db.connection_manager import gnosis_session_generator
from models.gnosis_model import NoteModel, ProjectModel
from notes.NoteService import NoteService
from routes.api_schemas import (
    NoteCreate,
    NoteResponse,
    NoteSummaryResponse,
    NoteUpdate,
)

router = APIRouter(prefix="/notes", tags=["notes"])

MAX_TITLE_LENGTH = 256

# Characters that would break [[Title]] and [[Title|alias]] wikilinks.
_FORBIDDEN_TITLE_CHARS = "[]|\n\r"


def _validated_title(title: str) -> str:
    title = title.strip()
    if not title:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Title must not be empty",
        )
    if len(title) > MAX_TITLE_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Title must be at most {MAX_TITLE_LENGTH} characters",
        )
    if any(char in title for char in _FORBIDDEN_TITLE_CHARS):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Title must not contain [, ], | or line breaks",
        )
    return title


def _raise_on_duplicate_title(session: Session, exc: IntegrityError) -> None:
    """Titles are unique per user via the functional index
    idx_notes_user_lower_title (which SQLAlchemy can't express as a
    constraint), so the violation is recognized by the index name in the
    driver error."""
    session.rollback()
    if "idx_notes_user_lower_title" in str(exc.orig):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A note with this title already exists",
        )
    raise exc


def _to_response(session: Session, note: NoteModel) -> NoteResponse:
    response = NoteResponse.model_validate(note)
    response.tags = NoteService.tags_for_note(session, note.id)
    return response


@router.get("", response_model=list[NoteSummaryResponse])
def list_notes(
    user: CurrentUser,
    session: Session = Depends(gnosis_session_generator),
) -> list[NoteSummaryResponse]:
    """Every note of the user (all projects) without its text, in
    case-insensitive title order."""
    notes = session.scalars(
        select(NoteModel)
        .where(NoteModel.user_id == user.id)
        .order_by(func.lower(NoteModel.title), NoteModel.id)
    ).all()
    tags = NoteService.tags_by_note(session, user.id)

    responses = []
    for note in notes:
        response = NoteSummaryResponse.model_validate(note)
        response.tags = tags.get(note.id, [])
        responses.append(response)
    return responses


@router.post("", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
def create_note(
    payload: NoteCreate,
    user: CurrentUser,
    session: Session = Depends(gnosis_session_generator),
) -> NoteResponse:
    project = get_owned(
        session, ProjectModel, payload.project_id, user, detail="Project not found"
    )
    note = NoteModel(
        title=_validated_title(payload.title),
        note=payload.note,
        project_id=project.id,
        user_id=user.id,
    )
    session.add(note)
    try:
        session.flush()
        NoteService.sync_note_tags(session, note)
        session.commit()
    except IntegrityError as exc:
        _raise_on_duplicate_title(session, exc)
    session.refresh(note)
    return _to_response(session, note)


@router.get("/{note_id}", response_model=NoteResponse)
def get_note(
    user: CurrentUser,
    note_id: int = Path(description="The id of the note"),
    session: Session = Depends(gnosis_session_generator),
) -> NoteResponse:
    note = get_owned(session, NoteModel, note_id, user, detail="Note not found")
    return _to_response(session, note)


@router.put("/{note_id}", response_model=NoteResponse)
def update_note(
    payload: NoteUpdate,
    user: CurrentUser,
    note_id: int = Path(description="The id of the note"),
    session: Session = Depends(gnosis_session_generator),
) -> NoteResponse:
    note = get_owned(session, NoteModel, note_id, user, detail="Note not found")
    project = get_owned(
        session, ProjectModel, payload.project_id, user, detail="Project not found"
    )
    note.title = _validated_title(payload.title)
    note.note = payload.note
    note.project_id = project.id
    try:
        session.flush()
        NoteService.sync_note_tags(session, note)
        session.commit()
    except IntegrityError as exc:
        _raise_on_duplicate_title(session, exc)
    session.refresh(note)
    return _to_response(session, note)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(
    user: CurrentUser,
    note_id: int = Path(description="The id of the note"),
    session: Session = Depends(gnosis_session_generator),
) -> None:
    note = get_owned(session, NoteModel, note_id, user, detail="Note not found")
    session.delete(note)
    session.flush()
    # The note_tags rows went with the note (ON DELETE CASCADE).
    NoteService.delete_unused_tags(session, user.id)
    session.commit()


@router.post("/{note_id}/views", status_code=status.HTTP_204_NO_CONTENT)
def record_note_view(
    user: CurrentUser,
    note_id: int = Path(description="The id of the note"),
    session: Session = Depends(gnosis_session_generator),
) -> None:
    """Record that the user opened the note, for the "recently viewed"
    ordering."""
    note = get_owned(session, NoteModel, note_id, user, detail="Note not found")
    session.execute(
        update(NoteModel)
        .where(NoteModel.id == note.id)
        .values(last_viewed_at=func.now())
    )
    session.commit()

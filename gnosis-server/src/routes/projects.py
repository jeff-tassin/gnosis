from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from auth.auth_utils import CurrentUser, get_owned
from db.connection_manager import gnosis_session_generator
from models.gnosis_model import NoteModel, ProjectModel
from routes.api_schemas import ProjectCreate, ProjectResponse, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["projects"])

MAX_NAME_LENGTH = 128


def _validated_name(name: str) -> str:
    name = name.strip()
    if not name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Project name must not be empty",
        )
    if len(name) > MAX_NAME_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Project name must be at most {MAX_NAME_LENGTH} characters",
        )
    return name


def _raise_on_duplicate_name(session: Session, exc: IntegrityError) -> None:
    """Names are unique per user via the functional index
    idx_projects_user_lower_name (which SQLAlchemy can't express as a
    constraint), so the violation is recognized by the index name in the
    driver error."""
    session.rollback()
    if "idx_projects_user_lower_name" in str(exc.orig):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A project with this name already exists",
        )
    raise exc


def _note_count(session: Session, project_id: int) -> int:
    return (
        session.scalar(
            select(func.count(NoteModel.id)).where(NoteModel.project_id == project_id)
        )
        or 0
    )


def _to_response(project: ProjectModel, note_count: int) -> ProjectResponse:
    response = ProjectResponse.model_validate(project)
    response.note_count = note_count
    return response


@router.get("", response_model=list[ProjectResponse])
def list_projects(
    user: CurrentUser,
    session: Session = Depends(gnosis_session_generator),
) -> list[ProjectResponse]:
    """The user's projects, alphabetical, each with its note count."""
    stmt = (
        select(ProjectModel, func.count(NoteModel.id))
        .join(NoteModel, NoteModel.project_id == ProjectModel.id, isouter=True)
        .where(ProjectModel.user_id == user.id)
        .group_by(ProjectModel.id)
        .order_by(func.lower(ProjectModel.name), ProjectModel.id)
    )
    return [_to_response(project, count) for project, count in session.execute(stmt)]


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    user: CurrentUser,
    session: Session = Depends(gnosis_session_generator),
) -> ProjectResponse:
    project = ProjectModel(name=_validated_name(payload.name), user_id=user.id)
    session.add(project)
    try:
        session.commit()
    except IntegrityError as exc:
        _raise_on_duplicate_name(session, exc)
    session.refresh(project)
    return _to_response(project, 0)


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    payload: ProjectUpdate,
    user: CurrentUser,
    project_id: int = Path(description="The id of the project"),
    session: Session = Depends(gnosis_session_generator),
) -> ProjectResponse:
    project = get_owned(
        session, ProjectModel, project_id, user, detail="Project not found"
    )
    project.name = _validated_name(payload.name)
    try:
        session.commit()
    except IntegrityError as exc:
        _raise_on_duplicate_name(session, exc)
    session.refresh(project)
    return _to_response(project, _note_count(session, project.id))


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    user: CurrentUser,
    project_id: int = Path(description="The id of the project"),
    session: Session = Depends(gnosis_session_generator),
) -> None:
    """Only an empty project can be deleted, so deleting a project never
    silently destroys notes."""
    project = get_owned(
        session, ProjectModel, project_id, user, detail="Project not found"
    )
    if _note_count(session, project.id) > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Move or delete the project's notes before deleting it",
        )
    session.delete(project)
    session.commit()

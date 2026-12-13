from datetime import datetime

from pydantic import BaseModel, ConfigDict


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    message: str
    username: str
    first_name: str


class MeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    username: str
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None


class ProjectBase(BaseModel):
    name: str


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(ProjectBase):
    pass


class ProjectResponse(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    # How many notes the project holds (populated by the projects routes).
    note_count: int = 0
    created_at: datetime
    updated_at: datetime | None = None


class NoteBase(BaseModel):
    title: str
    # The markdown text.
    note: str
    project_id: int


class NoteCreate(NoteBase):
    # Body optional so following an unresolved wikilink can create a note
    # from just its title.
    note: str = ""


class NoteUpdate(NoteBase):
    # The version of the note this save is based on (NoteResponse.version).
    # A save based on any other version than the current one is rejected.
    version: int


class NoteSummaryResponse(BaseModel):
    """A note without its text — what the sidebar list, the quick switcher,
    and wikilink resolution need."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    project_id: int
    # Tags found in the note text, '#' stripped (populated by the notes routes).
    tags: list[str] = []
    last_viewed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime | None = None


class NoteResponse(NoteSummaryResponse):
    note: str
    # Changes on every save of the note; sent back with the next save
    # (NoteUpdate.version).
    version: int


class TagResponse(BaseModel):
    # Without the leading '#'.
    tag: str
    # How many notes (in the requested scope) carry the tag.
    note_count: int

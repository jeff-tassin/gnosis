from datetime import datetime

from sqlalchemy import (
    CHAR,
    DateTime,
    Double,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class UserModel(Base):
    __tablename__ = "users"
    __table_args__ = {"schema": "gnosis"}

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Unique case-insensitively (idx_users_lower_username).
    username: Mapped[str] = mapped_column(String(64), nullable=False)
    email: Mapped[str | None] = mapped_column(String(256), nullable=True)
    first_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # bcrypt hash, never the plain password.
    password: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class SessionModel(Base):
    """A login session. The cookie carries a random token; only its SHA-256
    hex digest is stored here."""

    __tablename__ = "sessions"
    __table_args__ = {"schema": "gnosis"}

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("gnosis.users.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ProjectModel(Base):
    __tablename__ = "projects"
    __table_args__ = {"schema": "gnosis"}

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Unique per user case-insensitively (idx_projects_user_lower_name).
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("gnosis.users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class NoteModel(Base):
    __tablename__ = "notes"
    __table_args__ = {"schema": "gnosis"}

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Unique per user case-insensitively (idx_notes_user_lower_title);
    # wikilinks resolve to notes by title.
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    # The markdown text.
    note: Mapped[str] = mapped_column(Text, nullable=False)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("gnosis.projects.id"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("gnosis.users.id"), nullable=False
    )
    # Incremented on every save, whether or not anything changed; a view
    # (last_viewed_at) leaves it alone.
    version: Mapped[int] = mapped_column(
        Integer, server_default=text("1"), nullable=False
    )
    # When the owner last opened the note; drives the "recently viewed"
    # ordering. Does not bump updated_at (see the notes_updated_at trigger).
    last_viewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class TagModel(Base):
    __tablename__ = "tags"
    __table_args__ = {"schema": "gnosis"}

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Without the leading '#'. Unique per user case-insensitively
    # (idx_tags_user_lower_tag); the first-seen casing is kept.
    tag: Mapped[str] = mapped_column(String(128), nullable=False)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("gnosis.users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class NoteTagModel(Base):
    __tablename__ = "note_tags"
    __table_args__ = (
        UniqueConstraint("note_id", "tag_id"),
        {"schema": "gnosis"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    note_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("gnosis.notes.id", ondelete="CASCADE"), nullable=False
    )
    tag_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("gnosis.tags.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class TodoItemModel(Base):
    """A todo item: a line of a note that starts with #todo. Derived from the
    note's text on every save (NoteService.sync_todo_items)."""

    __tablename__ = "todo_items"
    __table_args__ = {"schema": "gnosis"}

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # What follows #todo on its line, as written. Not unique within a note.
    title: Mapped[str] = mapped_column(Text, nullable=False)
    # Counted from 1.
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    # Place in the project's manual order, lowest first. Not consecutive.
    position: Mapped[float] = mapped_column(Double, nullable=False)
    note_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("gnosis.notes.id", ondelete="CASCADE"), nullable=False
    )
    # Always the note's project.
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("gnosis.projects.id"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("gnosis.users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

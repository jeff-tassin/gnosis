import re

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from models.gnosis_model import NoteModel, NoteTagModel, TagModel


class NoteService:
    """Note-related logic shared by the routes: tag parsing and the
    note → tag association derived from note text."""

    # A tag is '#' at the start of the text or after whitespace, followed by
    # letters, digits, underscores, or hyphens, with '/' separating nested
    # levels: '#inbox', '#inbox/to-read'. Mirrored client-side in
    # gnosis-client/src/components/note/remarkGnosisLinks.ts.
    _TAG_PATTERN = re.compile(r"(?<!\S)#([\w-]+(?:/[\w-]+)*)")

    # Fenced code blocks (``` or ~~~, closed by a fence of the same kind or the
    # end of the text) and inline code spans. Tags are not recognized in code.
    _FENCED_CODE_PATTERN = re.compile(
        r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?(?:^ {0,3}\1[`~]*[ \t]*$|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    _INLINE_CODE_PATTERN = re.compile(r"(`+)(?!`).+?(?<!`)\1(?!`)", re.DOTALL)

    MAX_TAG_LENGTH = 128

    @staticmethod
    def strip_code(text: str) -> str:
        """The text with fenced code blocks and inline code spans removed."""
        text = NoteService._FENCED_CODE_PATTERN.sub("\n", text)
        return NoteService._INLINE_CODE_PATTERN.sub(" ", text)

    @staticmethod
    def parse_tags(text: str) -> list[str]:
        """Extract the tags from note text, '#' stripped.

        Tags are returned in order of first appearance, de-duplicated
        case-insensitively with the first-seen casing preserved. As in
        Obsidian, a tag must contain at least one non-numeric character
        ('#1984' is not a tag), and tags inside code are ignored.
        """
        seen: set[str] = set()
        tags: list[str] = []
        for match in NoteService._TAG_PATTERN.finditer(NoteService.strip_code(text)):
            tag = match.group(1)
            if tag.replace("/", "").isdigit():
                continue
            if len(tag) > NoteService.MAX_TAG_LENGTH:
                continue
            key = tag.lower()
            if key not in seen:
                seen.add(key)
                tags.append(tag)
        return tags

    @staticmethod
    def sync_note_tags(session: Session, note: NoteModel) -> None:
        """Replace the note's tag associations with the tags currently present
        in its text, creating tag rows as needed and dropping the user's tags
        that no note references any more.

        Inserts use ON CONFLICT DO NOTHING so concurrent saves introducing the
        same tag cannot trip the unique index. Left uncommitted; the caller
        owns the transaction.
        """
        tags = NoteService.parse_tags(note.note)

        for tag in tags:
            session.execute(
                insert(TagModel)
                .values(user_id=note.user_id, tag=tag)
                .on_conflict_do_nothing()
            )

        session.execute(delete(NoteTagModel).where(NoteTagModel.note_id == note.id))

        if tags:
            tag_ids = session.scalars(
                select(TagModel.id).where(
                    TagModel.user_id == note.user_id,
                    func.lower(TagModel.tag).in_([tag.lower() for tag in tags]),
                )
            ).all()
            for tag_id in tag_ids:
                session.execute(
                    insert(NoteTagModel)
                    .values(note_id=note.id, tag_id=tag_id)
                    .on_conflict_do_nothing()
                )

        NoteService.delete_unused_tags(session, note.user_id)

    @staticmethod
    def delete_unused_tags(session: Session, user_id: int) -> None:
        """Drop the user's tags that no note references. Left uncommitted."""
        session.execute(
            delete(TagModel).where(
                TagModel.user_id == user_id,
                ~select(NoteTagModel.id)
                .where(NoteTagModel.tag_id == TagModel.id)
                .exists(),
            )
        )

    @staticmethod
    def tags_by_note(session: Session, user_id: int) -> dict[int, list[str]]:
        """Every tagged note of the user mapped to its tags, alphabetical."""
        stmt = (
            select(NoteTagModel.note_id, TagModel.tag)
            .join(TagModel, TagModel.id == NoteTagModel.tag_id)
            .where(TagModel.user_id == user_id)
            .order_by(func.lower(TagModel.tag))
        )
        tags: dict[int, list[str]] = {}
        for note_id, tag in session.execute(stmt):
            tags.setdefault(note_id, []).append(tag)
        return tags

    @staticmethod
    def tags_for_note(session: Session, note_id: int) -> list[str]:
        """The note's tags, alphabetical."""
        stmt = (
            select(TagModel.tag)
            .join(NoteTagModel, NoteTagModel.tag_id == TagModel.id)
            .where(NoteTagModel.note_id == note_id)
            .order_by(func.lower(TagModel.tag))
        )
        return list(session.scalars(stmt).all())

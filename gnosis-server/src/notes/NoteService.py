import re
from collections import defaultdict, deque
from dataclasses import dataclass

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from models.gnosis_model import (
    NoteModel,
    NoteTagModel,
    ProjectModel,
    TagModel,
    TodoItemModel,
)


@dataclass(frozen=True)
class TodoLineData:
    """A line of note text that defines a todo item."""

    line_number: int
    title: str


class NoteService:
    """Note-related logic shared by the routes: parsing tags and
    todo items out of note text, and storing what was parsed."""

    # A tag is '#' at the start of the text or after whitespace, followed by
    # letters, digits, underscores, or hyphens, with '/' separating nested
    # levels: '#inbox', '#inbox/to-read'. Mirrored client-side in
    # gnosis-client/src/components/note/remarkGnosisLinks.ts.
    _TAG_PATTERN = re.compile(r"(?<!\S)#([\w-]+(?:/[\w-]+)*)")

    # Fenced code blocks (``` or ~~~, closed by a fence of the same kind or the
    # end of the text) and inline code spans. Tags and todo items are not
    # recognized in code.
    _FENCED_CODE_PATTERN = re.compile(
        r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?(?:^ {0,3}\1[`~]*[ \t]*$|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    _INLINE_CODE_PATTERN = re.compile(r"(`+)(?!`).+?(?<!`)\1(?!`)", re.DOTALL)

    # A todo item is a line whose first text is exactly '#todo', then at least
    # one space, then the title.
    _TODO_PATTERN = re.compile(r"^ *(#todo) (.*)$", re.MULTILINE)

    MAX_TAG_LENGTH = 128

    @staticmethod
    def blank_code(text: str) -> str:
        """The text with fenced code blocks and inline code spans overwritten by
        spaces. Every other character, and every line break, keeps its place."""

        def blank(match: re.Match[str]) -> str:
            return re.sub(r"[^\n]", " ", match.group())

        text = NoteService._FENCED_CODE_PATTERN.sub(blank, text)
        return NoteService._INLINE_CODE_PATTERN.sub(blank, text)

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
        for match in NoteService._TAG_PATTERN.finditer(NoteService.blank_code(text)):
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
    def parse_todo_lines(text: str) -> list[TodoLineData]:
        """The lines of note text that define a todo item, in order.

        The title is the rest of the line as written, trimmed: it may contain
        tags, wikilinks and inline code. A '#todo' inside code or without a
        title defines no item.
        """
        # Matched against the original text, because a title keeps its code
        # spans; the blanked text only tells whether the '#todo' is in code.
        without_code = NoteService.blank_code(text)
        todo_lines: list[TodoLineData] = []
        for match in NoteService._TODO_PATTERN.finditer(text):
            title = match.group(2).strip()
            if not title or without_code[match.start(1)] != "#":
                continue
            line_number = text.count("\n", 0, match.start()) + 1
            todo_lines.append(TodoLineData(line_number=line_number, title=title))
        return todo_lines

    @staticmethod
    def sync_todo_items(session: Session, note: NoteModel) -> None:
        """Bring the note's todo items up to date with its text and project.

        Items are matched to lines by title; equal titles are matched in order
        of appearance. A matched item keeps its row, so also its place in the
        manual order, unless the note moved to another project: then its items
        join the end of that project's order, in the order they had. Lines
        without an item get a new one at the end, and items without a line are
        deleted. Left uncommitted; the caller owns the transaction.
        """
        items_by_title: defaultdict[str, deque[TodoItemModel]] = defaultdict(deque)
        for item in session.scalars(
            select(TodoItemModel)
            .where(
                TodoItemModel.note_id == note.id,
                TodoItemModel.user_id == note.user_id,
            )
            .order_by(TodoItemModel.line_number)
        ):
            items_by_title[item.title].append(item)

        moved: list[TodoItemModel] = []
        added: list[TodoItemModel] = []
        for line in NoteService.parse_todo_lines(note.note):
            if items_by_title[line.title]:
                item = items_by_title[line.title].popleft()
                item.line_number = line.line_number
                if item.project_id != note.project_id:
                    moved.append(item)
            else:
                added.append(
                    TodoItemModel(
                        title=line.title,
                        line_number=line.line_number,
                        note_id=note.id,
                        user_id=note.user_id,
                    )
                )

        for unmatched in items_by_title.values():
            for item in unmatched:
                session.delete(item)

        moved.sort(key=lambda item: item.position)
        to_append = moved + added
        if to_append:
            end = NoteService._lock_end_of_manual_order(session, note.project_id)
            for offset, item in enumerate(to_append, start=1):
                item.project_id = note.project_id
                item.position = end + offset
            session.add_all(added)
        session.flush()

    @staticmethod
    def lock_manual_order(session: Session, project_id: int) -> None:
        """Lock the project's manual order until the transaction ends.

        Every change to todo item positions takes this lock first, so that
        simultaneous saves and moves do not pick the same positions.
        """
        session.execute(
            select(ProjectModel.id)
            .where(ProjectModel.id == project_id)
            .with_for_update(key_share=True)
        )

    @staticmethod
    def _lock_end_of_manual_order(session: Session, project_id: int) -> float:
        """The highest position in the project's manual order, 0 if it has no
        todo items. Locks the manual order first (lock_manual_order)."""
        NoteService.lock_manual_order(session, project_id)
        return (
            session.scalar(
                select(func.max(TodoItemModel.position)).where(
                    TodoItemModel.project_id == project_id
                )
            )
            or 0
        )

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

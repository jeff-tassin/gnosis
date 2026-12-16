"""todo_items"""

from alembic import op

revision = "20261216171745"
down_revision = "20261216000000"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
-- Todo items are derived from note text (lines starting with #todo) on every
-- save. Notes written before this table existed get theirs on their next save.
CREATE TABLE gnosis.todo_items (
    id INT4 GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title TEXT NOT NULL,
    -- The line of the note that defines the item, counted from 1.
    line_number INT4 NOT NULL,
    -- Place in the project's manual order, lowest first. Fractional, so that an
    -- item can be moved between two others by changing only its own row.
    position FLOAT8 NOT NULL,
    note_id INT4 NOT NULL REFERENCES gnosis.notes(id) ON DELETE CASCADE,
    -- Always the note's project.
    project_id INT4 NOT NULL REFERENCES gnosis.projects(id),
    user_id INT4 NOT NULL REFERENCES gnosis.users(id),
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ
);

CREATE INDEX idx_todo_items_note_id ON gnosis.todo_items(note_id);
CREATE INDEX idx_todo_items_project_id_position
    ON gnosis.todo_items(project_id, position);

CREATE TRIGGER todo_items_updated_at
    BEFORE UPDATE ON gnosis.todo_items
    FOR EACH ROW
    EXECUTE FUNCTION gnosis.update_updated_at();
""")


def downgrade() -> None:
    op.execute("DROP TABLE gnosis.todo_items")

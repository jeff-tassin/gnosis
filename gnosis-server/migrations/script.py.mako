"""${message}"""

from alembic import op

revision = "${up_revision}"
down_revision = "${down_revision}"
branch_labels = None
depends_on = None


# Plain SQL. Write a colon that starts a word as \\: (outside of ::casts), or it
# is read as a bind parameter. Do not import the app's models: they change, and
# this file must not.


def upgrade() -> None:
    op.execute("""
    """)


# If this cannot be undone, raise IrreversibleError (from db.migrations) with the
# reason.
def downgrade() -> None:
    op.execute("""
    """)

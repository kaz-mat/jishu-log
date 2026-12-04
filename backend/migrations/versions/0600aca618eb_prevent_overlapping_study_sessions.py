"""prevent overlapping study sessions

Revision ID: 0600aca618eb
Revises: cf56e82fca9a
Create Date: 2026-12-04 16:35:03.316373

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0600aca618eb"
down_revision: str | Sequence[str] | None = "cf56e82fca9a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # 排他制約（GiST）で、整数の user_id を = で比べるための拡張機能
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    # op.create_exclude_constraint は tstzrange(...) のような式を扱えないので、
    # SQL を直接書く
    op.execute(
        """
        ALTER TABLE study_sessions
        ADD CONSTRAINT ex_study_sessions_no_overlap
        EXCLUDE USING gist (user_id WITH =, tstzrange(started_at, ended_at) WITH &&)
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    # 拡張機能は、ほかでも使われる可能性があるので残す
    op.drop_constraint("ex_study_sessions_no_overlap", "study_sessions")

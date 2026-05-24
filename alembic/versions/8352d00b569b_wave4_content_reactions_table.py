"""wave4: content reactions table

Revision ID: 8352d00b569b
Revises: 813ad05a1957
Create Date: 2026-05-24 11:31:30.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8352d00b569b"
down_revision: Union[str, Sequence[str], None] = "813ad05a1957"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "content_reactions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("target_id", sa.Integer(), nullable=False),
        sa.Column(
            "target_type",
            sa.Enum("post", "reel", name="contentreactiontype"),
            nullable=False,
        ),
        sa.Column("emoji", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "target_id", "target_type", name="uq_content_reaction"
        ),
    )
    with op.batch_alter_table("content_reactions", schema=None) as batch_op:
        batch_op.create_index(
            "ix_content_reactions_target", ["target_type", "target_id"], unique=False
        )
        batch_op.create_index(
            "ix_content_reactions_user_id", ["user_id"], unique=False
        )
        batch_op.create_index("ix_content_reactions_id", ["id"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("content_reactions", schema=None) as batch_op:
        batch_op.drop_index("ix_content_reactions_id")
        batch_op.drop_index("ix_content_reactions_user_id")
        batch_op.drop_index("ix_content_reactions_target")
    op.drop_table("content_reactions")

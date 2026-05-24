"""wave4: comments allow reel target

Revision ID: c524a1ba7568
Revises: 8352d00b569b
Create Date: 2026-05-24 11:34:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c524a1ba7568"
down_revision: Union[str, Sequence[str], None] = "8352d00b569b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("comments", schema=None) as batch_op:
        batch_op.add_column(sa.Column("reel_id", sa.Integer(), nullable=True))
        batch_op.alter_column("post_id", existing_type=sa.Integer(), nullable=True)
        batch_op.create_index("ix_comments_reel_id", ["reel_id"], unique=False)
        batch_op.create_foreign_key(
            "fk_comments_reel",
            "reels",
            ["reel_id"],
            ["id"],
            ondelete="CASCADE",
        )


def downgrade() -> None:
    with op.batch_alter_table("comments", schema=None) as batch_op:
        batch_op.drop_constraint("fk_comments_reel", type_="foreignkey")
        batch_op.drop_index("ix_comments_reel_id")
        batch_op.alter_column("post_id", existing_type=sa.Integer(), nullable=False)
        batch_op.drop_column("reel_id")

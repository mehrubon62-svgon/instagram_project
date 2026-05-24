"""wave4: share-to-chat (post/reel messages)

Revision ID: 813ad05a1957
Revises: 4c470f26b076
Create Date: 2026-05-24 11:29:58.281178
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "813ad05a1957"
down_revision: Union[str, Sequence[str], None] = "4c470f26b076"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("messages", schema=None) as batch_op:
        batch_op.add_column(sa.Column("shared_post_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("shared_reel_id", sa.Integer(), nullable=True))
        batch_op.create_index(
            "ix_messages_shared_post_id", ["shared_post_id"], unique=False
        )
        batch_op.create_index(
            "ix_messages_shared_reel_id", ["shared_reel_id"], unique=False
        )
        batch_op.create_foreign_key(
            "fk_messages_shared_post",
            "posts",
            ["shared_post_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            "fk_messages_shared_reel",
            "reels",
            ["shared_reel_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("messages", schema=None) as batch_op:
        batch_op.drop_constraint("fk_messages_shared_reel", type_="foreignkey")
        batch_op.drop_constraint("fk_messages_shared_post", type_="foreignkey")
        batch_op.drop_index("ix_messages_shared_reel_id")
        batch_op.drop_index("ix_messages_shared_post_id")
        batch_op.drop_column("shared_reel_id")
        batch_op.drop_column("shared_post_id")

"""wave2: group chats — migrate Chat to multi-participant and backfill direct chats

Revision ID: 7fd95ca46284
Revises: 5a1374101d88
Create Date: 2026-05-24 00:55:12.068282
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7fd95ca46284"
down_revision: Union[str, Sequence[str], None] = "5a1374101d88"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1) Create the chat_participants table
    op.create_table(
        "chat_participants",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("chat_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column(
            "role",
            sa.Enum("owner", "admin", "member", name="chatrole"),
            nullable=False,
            server_default="member",
        ),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_read_message_id", sa.Integer(), nullable=True),
        sa.Column("is_muted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.ForeignKeyConstraint(["chat_id"], ["chats.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("chat_id", "user_id", name="uq_chat_participant"),
    )
    with op.batch_alter_table("chat_participants", schema=None) as batch_op:
        batch_op.create_index("ix_chat_participants_chat_id", ["chat_id"], unique=False)
        batch_op.create_index("ix_chat_participants_id", ["id"], unique=False)
        batch_op.create_index("ix_chat_participants_user_id", ["user_id"], unique=False)

    # 2) Add the new columns to chats with server_default
    with op.batch_alter_table("chats", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "type",
                sa.Enum("direct", "group", name="chattype"),
                nullable=False,
                server_default="direct",
            )
        )
        batch_op.add_column(sa.Column("name", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("avatar_url", sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column("owner_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_chats_type", ["type"], unique=False)

    # 3) Backfill: for each old chat, create the two participants
    bind = op.get_bind()
    rows = bind.execute(
        sa.text("SELECT id, user_a_id, user_b_id FROM chats")
    ).fetchall()
    for chat_id, ua, ub in rows:
        bind.execute(
            sa.text(
                "INSERT INTO chat_participants "
                "(chat_id, user_id, role, joined_at, is_muted) VALUES "
                "(:cid, :uid, 'member', CURRENT_TIMESTAMP, 0)"
            ),
            {"cid": chat_id, "uid": ua},
        )
        bind.execute(
            sa.text(
                "INSERT INTO chat_participants "
                "(chat_id, user_id, role, joined_at, is_muted) VALUES "
                "(:cid, :uid, 'member', CURRENT_TIMESTAMP, 0)"
            ),
            {"cid": chat_id, "uid": ub},
        )

    # 4) Drop the legacy columns and related constraints
    with op.batch_alter_table("chats", schema=None) as batch_op:
        batch_op.drop_index("ix_chats_user_a_id")
        batch_op.drop_index("ix_chats_user_b_id")
        batch_op.drop_constraint("uq_chat_pair", type_="unique")
        batch_op.drop_column("user_b_id")
        batch_op.drop_column("user_a_id")
        batch_op.create_foreign_key(
            "fk_chats_owner", "users", ["owner_id"], ["id"], ondelete="SET NULL"
        )

    # 5) Drop server_default — it was only needed for the backfill, the model has none
    with op.batch_alter_table("chats", schema=None) as batch_op:
        batch_op.alter_column("type", server_default=None, existing_nullable=False,
                              existing_type=sa.Enum("direct", "group", name="chattype"))


def downgrade() -> None:
    with op.batch_alter_table("chats", schema=None) as batch_op:
        batch_op.add_column(sa.Column("user_a_id", sa.INTEGER(), nullable=True))
        batch_op.add_column(sa.Column("user_b_id", sa.INTEGER(), nullable=True))

    bind = op.get_bind()
    rows = bind.execute(
        sa.text(
            "SELECT chat_id, user_id FROM chat_participants "
            "ORDER BY chat_id, joined_at ASC"
        )
    ).fetchall()
    by_chat: dict[int, list[int]] = {}
    for cid, uid in rows:
        by_chat.setdefault(cid, []).append(uid)
    for cid, uids in by_chat.items():
        if len(uids) >= 2:
            a, b = sorted(uids[:2])
            bind.execute(
                sa.text("UPDATE chats SET user_a_id=:a, user_b_id=:b WHERE id=:id"),
                {"a": a, "b": b, "id": cid},
            )

    with op.batch_alter_table("chats", schema=None) as batch_op:
        batch_op.drop_constraint("fk_chats_owner", type_="foreignkey")
        batch_op.drop_index("ix_chats_type")
        batch_op.drop_column("type")
        batch_op.drop_column("name")
        batch_op.drop_column("avatar_url")
        batch_op.drop_column("owner_id")
        batch_op.create_unique_constraint("uq_chat_pair", ["user_a_id", "user_b_id"])
        batch_op.create_index("ix_chats_user_a_id", ["user_a_id"], unique=False)
        batch_op.create_index("ix_chats_user_b_id", ["user_b_id"], unique=False)
        batch_op.create_foreign_key(None, "users", ["user_a_id"], ["id"], ondelete="CASCADE")
        batch_op.create_foreign_key(None, "users", ["user_b_id"], ["id"], ondelete="CASCADE")

    op.drop_table("chat_participants")

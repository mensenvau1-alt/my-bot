"""telegram video upload fields + upload sessions

Revision ID: 0002_telegram_video
Revises: 0001_initial
Create Date: 2026-12-12
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0002_telegram_video"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


EPISODE_COLUMNS = [
    ("storage", sa.Column("storage", sa.String(16), server_default="url")),
    ("telegram_file_id", sa.Column("telegram_file_id", sa.String(255))),
    ("telegram_file_unique_id", sa.Column("telegram_file_unique_id", sa.String(128))),
    ("telegram_media_kind", sa.Column("telegram_media_kind", sa.String(16))),
    ("telegram_file_name", sa.Column("telegram_file_name", sa.String(255))),
    ("telegram_mime_type", sa.Column("telegram_mime_type", sa.String(128))),
    ("telegram_file_size", sa.Column("telegram_file_size", sa.BigInteger())),
    ("telegram_duration", sa.Column("telegram_duration", sa.Integer(), server_default="0")),
    ("telegram_width", sa.Column("telegram_width", sa.Integer())),
    ("telegram_height", sa.Column("telegram_height", sa.Integer())),
    ("telegram_thumbnail_file_id", sa.Column("telegram_thumbnail_file_id", sa.String(255))),
    ("uploaded_via", sa.Column("uploaded_via", sa.String(16))),
    ("uploaded_by", sa.Column("uploaded_by", sa.BigInteger())),
]


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    existing_columns = {column["name"] for column in inspector.get_columns("episodes")}
    index_names = {index["name"] for index in inspector.get_indexes("episodes")}

    # Idempotent: some databases were created with create_all() before migrations ran.
    with op.batch_alter_table("episodes") as batch:
        for name, column in EPISODE_COLUMNS:
            if name not in existing_columns:
                batch.add_column(column)
    if "ix_episodes_storage" not in index_names:
        op.create_index("ix_episodes_storage", "episodes", ["storage"])
    if "ix_episodes_telegram_file_id" not in index_names:
        op.create_index("ix_episodes_telegram_file_id", "episodes", ["telegram_file_id"])

    if "upload_sessions" in inspector.get_table_names():
        return

    op.create_table(
        "upload_sessions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("admin_telegram_id", sa.BigInteger, nullable=False),
        sa.Column("anime_id", sa.Integer, sa.ForeignKey("anime.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(16), server_default="active"),
        sa.Column("next_number", sa.Integer, server_default="1"),
        sa.Column("uploaded_count", sa.Integer, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_upload_sessions_admin_telegram_id", "upload_sessions", ["admin_telegram_id"])
    op.create_index("ix_upload_sessions_anime_id", "upload_sessions", ["anime_id"])
    op.create_index("ix_upload_sessions_status", "upload_sessions", ["status"])


def downgrade() -> None:
    op.drop_index("ix_upload_sessions_status", table_name="upload_sessions")
    op.drop_index("ix_upload_sessions_anime_id", table_name="upload_sessions")
    op.drop_index("ix_upload_sessions_admin_telegram_id", table_name="upload_sessions")
    op.drop_table("upload_sessions")

    op.drop_index("ix_episodes_telegram_file_id", table_name="episodes")
    op.drop_index("ix_episodes_storage", table_name="episodes")
    with op.batch_alter_table("episodes") as batch:
        for name, _ in EPISODE_COLUMNS:
            batch.drop_column(name)

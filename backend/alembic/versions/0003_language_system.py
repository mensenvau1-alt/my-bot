"""interface language for users + dubbing languages for anime

Revision ID: 0003_language_system
Revises: 0002_telegram_video
Create Date: 2026-12-12
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0003_language_system"
down_revision = "0002_telegram_video"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    user_columns = {column["name"] for column in inspector.get_columns("users")}
    if "language" not in user_columns:
        with op.batch_alter_table("users") as batch:
            batch.add_column(sa.Column("language", sa.String(8), server_default="uz"))

    anime_columns = {column["name"] for column in inspector.get_columns("anime")}
    if "dubbing_languages" not in anime_columns:
        with op.batch_alter_table("anime") as batch:
            # JSON keeps SQLite and PostgreSQL compatible.
            batch.add_column(sa.Column("dubbing_languages", sa.JSON(), nullable=True))

    # Backfill the dubbing list from the older free-text audio language field.
    # PostgreSQL needs a cast from text to json; SQLite stores JSON as text.
    if bind.dialect.name == "postgresql":
        bind.execute(sa.text(
            "UPDATE anime SET dubbing_languages = CAST(:value AS json) "
            "WHERE dubbing_languages IS NULL"
        ), {"value": '["uz"]'})
    else:
        bind.execute(sa.text(
            "UPDATE anime SET dubbing_languages = :value "
            "WHERE dubbing_languages IS NULL"
        ), {"value": '["uz"]'})


def downgrade() -> None:
    with op.batch_alter_table("anime") as batch:
        batch.drop_column("dubbing_languages")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("language")

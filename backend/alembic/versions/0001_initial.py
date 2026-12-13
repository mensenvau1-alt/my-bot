"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-12
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("telegram_id", sa.Integer, nullable=False, unique=True),
        sa.Column("username", sa.String(64)),
        sa.Column("first_name", sa.String(128), nullable=False, server_default="Friend"),
        sa.Column("last_name", sa.String(128)),
        sa.Column("photo_url", sa.String(512)),
        sa.Column("language_code", sa.String(12)),
        sa.Column("referral_code", sa.String(16), nullable=False, unique=True),
        sa.Column("referred_by_id", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("points", sa.Integer, nullable=False, server_default="0"),
        sa.Column("is_banned", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("ban_reason", sa.String(255)),
        sa.Column("is_admin", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("is_verified", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("last_active_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_users_telegram_id", "users", ["telegram_id"])
    op.create_index("ix_users_referral_code", "users", ["referral_code"])

    op.create_table(
        "genres",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(64), nullable=False, unique=True),
        sa.Column("slug", sa.String(64), nullable=False, unique=True),
        sa.Column("emoji", sa.String(8)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_genres_slug", "genres", ["slug"])

    op.create_table(
        "anime",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("slug", sa.String(160), nullable=False, unique=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("alt_title", sa.String(200)),
        sa.Column("description", sa.Text, server_default=""),
        sa.Column("poster_url", sa.String(512)),
        sa.Column("cover_url", sa.String(512)),
        sa.Column("year", sa.Integer, server_default="2024"),
        sa.Column("rating", sa.Float, server_default="0"),
        sa.Column("episodes_total", sa.Integer, server_default="0"),
        sa.Column("status", sa.String(32), server_default="ongoing"),
        sa.Column("language", sa.String(32), server_default="Japanese"),
        sa.Column("subtitle_languages", sa.JSON),
        sa.Column("age_rating", sa.String(16)),
        sa.Column("studio", sa.String(128)),
        sa.Column("legal_source_url", sa.String(512)),
        sa.Column("is_published", sa.Boolean, server_default=sa.true()),
        sa.Column("views_count", sa.Integer, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_anime_slug", "anime", ["slug"])
    op.create_index("ix_anime_title", "anime", ["title"])
    op.create_index("ix_anime_year", "anime", ["year"])

    op.create_table(
        "anime_genres",
        sa.Column("anime_id", sa.Integer, sa.ForeignKey("anime.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("genre_id", sa.Integer, sa.ForeignKey("genres.id", ondelete="CASCADE"), primary_key=True),
    )

    op.create_table(
        "episodes",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("anime_id", sa.Integer, sa.ForeignKey("anime.id", ondelete="CASCADE"), nullable=False),
        sa.Column("number", sa.Integer, nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("thumbnail_url", sa.String(512)),
        sa.Column("video_url", sa.String(512)),
        sa.Column("duration", sa.Integer, server_default="24"),
        sa.Column("air_date", sa.DateTime(timezone=True)),
        sa.Column("is_published", sa.Boolean, server_default=sa.true()),
        sa.Column("announced", sa.Boolean, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("anime_id", "number", name="uq_episode_anime_number"),
    )

    op.create_table(
        "favorites",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("anime_id", sa.Integer, sa.ForeignKey("anime.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("user_id", "anime_id", name="uq_favorite"),
    )

    op.create_table(
        "anime_views",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("anime_id", sa.Integer, sa.ForeignKey("anime.id", ondelete="CASCADE"), nullable=False),
        sa.Column("viewed_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "channels",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("chat_id", sa.String(64), nullable=False, unique=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("username", sa.String(128)),
        sa.Column("invite_link", sa.String(255), nullable=False),
        sa.Column("require_subscription", sa.Boolean, server_default=sa.false()),
        sa.Column("auto_post", sa.Boolean, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "channel_posts",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("anime_id", sa.Integer, sa.ForeignKey("anime.id", ondelete="CASCADE")),
        sa.Column("episode_id", sa.Integer, sa.ForeignKey("episodes.id", ondelete="SET NULL")),
        sa.Column("channel_id", sa.Integer, sa.ForeignKey("channels.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(16), server_default="anime"),
        sa.Column("message_id", sa.Integer),
        sa.Column("status", sa.String(16), server_default="scheduled"),
        sa.Column("scheduled_at", sa.DateTime(timezone=True)),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.Column("error", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("kind", sa.String(32), server_default="system"),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("body", sa.Text, server_default=""),
        sa.Column("anime_id", sa.Integer, sa.ForeignKey("anime.id", ondelete="SET NULL")),
        sa.Column("is_read", sa.Boolean, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "broadcasts",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("image_url", sa.String(512)),
        sa.Column("status", sa.String(16), server_default="pending"),
        sa.Column("sent_count", sa.Integer, server_default="0"),
        sa.Column("failed_count", sa.Integer, server_default="0"),
        sa.Column("created_by", sa.String(128)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(64), primary_key=True),
        sa.Column("value", sa.JSON),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "admin_users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("email", sa.String(160), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("name", sa.String(120), server_default="Admin"),
        sa.Column("role", sa.String(24), server_default="admin"),
        sa.Column("is_active", sa.Boolean, server_default=sa.true()),
        sa.Column("last_login_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("level", sa.String(16), server_default="info"),
        sa.Column("source", sa.String(48), server_default="api"),
        sa.Column("message", sa.Text, nullable=False),
        sa.Column("meta", sa.JSON),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )


def downgrade() -> None:
    for table in ("audit_logs", "admin_users", "app_settings", "broadcasts", "notifications",
                  "channel_posts", "channels", "anime_views", "favorites", "episodes",
                  "anime_genres", "anime", "genres", "users"):
        op.drop_table(table)

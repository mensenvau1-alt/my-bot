"""Episode storage helpers, including Telegram-hosted videos.

Videos uploaded through the bot are stored as a Telegram ``file_id`` only.
The file never passes through our storage: the bot sends it again by id.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Anime, Episode


@dataclass
class TelegramMedia:
    file_id: str
    file_unique_id: str
    media_kind: str = "video"  # video | document
    file_name: str | None = None
    mime_type: str | None = None
    file_size: int | None = None
    duration: int = 0
    width: int | None = None
    height: int | None = None
    thumbnail_file_id: str | None = None


async def existing_numbers(db: AsyncSession, anime_id: int) -> set[int]:
    rows = await db.execute(select(Episode.number).where(Episode.anime_id == anime_id))
    return set(rows.scalars())


async def next_number(db: AsyncSession, anime_id: int, start: int = 1) -> int:
    numbers = await existing_numbers(db, anime_id)
    number = max(start, 1)
    while number in numbers:
        number += 1
    return number


async def count_episodes(db: AsyncSession, anime_id: int) -> int:
    return (await db.execute(select(func.count(Episode.id)).where(Episode.anime_id == anime_id))).scalar_one()


async def save_telegram_episode(
    db: AsyncSession,
    anime: Anime,
    media: TelegramMedia,
    *,
    number: int | None = None,
    title: str | None = None,
    description: str | None = None,
    uploaded_by: int | None = None,
    is_published: bool = True,
) -> tuple[Episode, int | None]:
    """Create an episode from a Telegram video.

    Returns ``(episode, duplicate_number)``. When the requested number already exists,
    the episode is saved with the next free number and the conflicting number is returned
    so the bot can warn the admin.
    """
    requested = max(number or 1, 1)
    numbers = await existing_numbers(db, anime.id)
    duplicate: int | None = requested if requested in numbers else None
    final_number = requested
    while final_number in numbers:
        final_number += 1

    duration_minutes = max(round((media.duration or 0) / 60), 1) if media.duration else 24
    episode = Episode(
        anime_id=anime.id,
        number=final_number,
        title=title or (media.file_name or f"{final_number}-qism"),
        description=description,
        storage="telegram",
        telegram_file_id=media.file_id,
        telegram_file_unique_id=media.file_unique_id,
        telegram_media_kind=media.media_kind,
        telegram_file_name=media.file_name,
        telegram_mime_type=media.mime_type,
        telegram_file_size=media.file_size,
        telegram_duration=media.duration,
        telegram_width=media.width,
        telegram_height=media.height,
        telegram_thumbnail_file_id=media.thumbnail_file_id,
        uploaded_via="bot",
        uploaded_by=uploaded_by,
        duration=duration_minutes,
        air_date=datetime.now(UTC),
        is_published=is_published,
        announced=False,
    )
    db.add(episode)
    try:
        await db.commit()
    except IntegrityError:
        # Concurrent upload took the number; retry once with a fresh number.
        await db.rollback()
        episode.number = await next_number(db, anime.id, final_number)
        db.add(episode)
        await db.commit()
    await db.refresh(episode)

    if episode.number > anime.episodes_total:
        anime.episodes_total = episode.number
        await db.commit()
    return episode, duplicate


async def attach_telegram_video(db: AsyncSession, episode: Episode, media: TelegramMedia) -> Episode:
    """Attach or replace a Telegram video on an existing episode (admin edits)."""
    episode.storage = "telegram"
    episode.telegram_file_id = media.file_id
    episode.telegram_file_unique_id = media.file_unique_id
    episode.telegram_media_kind = media.media_kind
    episode.telegram_file_name = media.file_name
    episode.telegram_mime_type = media.mime_type
    episode.telegram_file_size = media.file_size
    episode.telegram_duration = media.duration
    episode.telegram_width = media.width
    episode.telegram_height = media.height
    episode.telegram_thumbnail_file_id = media.thumbnail_file_id
    if media.duration:
        episode.duration = max(round(media.duration / 60), 1)
    await db.commit()
    await db.refresh(episode)
    return episode


def episode_deep_link(episode_id: int, bot_username: str) -> str:
    return f"https://t.me/{bot_username}?start=ep_{episode_id}"


def parse_episode_start(value: str | None) -> int | None:
    if not value or not value.startswith("ep_"):
        return None
    suffix = value[3:]
    return int(suffix) if suffix.isdigit() else None


def human_size(size: int | None) -> str:
    if not size:
        return "unknown size"
    mb = size / (1024 * 1024)
    if mb >= 1024:
        return f"{mb / 1024:.2f} GB"
    return f"{mb:.1f} MB"

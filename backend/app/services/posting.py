"""Channel automation: render anime posts, publish, schedule, dedupe."""
from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.models import Anime, Channel, ChannelPost, Episode
from app.services import telegram

log = get_logger(__name__)


def _escape(text: str | None) -> str:
    if not text:
        return ""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render_anime_caption(anime: Anime) -> str:
    genres = ", ".join(g.name for g in anime.genres[:4]) or "—"
    lines = [
        f"<b>{_escape(anime.title)}</b>",
        f"<i>{_escape(anime.alt_title)}</i>" if anime.alt_title else "",
        "",
        _escape(anime.description)[:600],
        "",
        f"⭐ <b>Rating:</b> {anime.rating:.1f}/10",
        f"📅 <b>Year:</b> {anime.year}",
        f"📺 <b>Episodes:</b> {anime.episodes_total}",
        f"🎭 <b>Genres:</b> {genres}",
        f"🟢 <b>Status:</b> {anime.status.title()}",
    ]
    return "\n".join(line for line in lines if line is not None).strip()


def anime_markup(anime: Anime) -> dict:
    # Telegram rejects localhost URLs, so fall back to the bot link until the app is public.
    from app.bot.keyboards import has_public_miniapp

    url = (f"{settings.miniapp_url.rstrip('/')}?anime={anime.slug}" if has_public_miniapp()
           else f"https://t.me/{settings.bot_username}")
    return {
        "inline_keyboard": [
            [{"text": "▶️ Watch now", "url": url}],
            [{"text": "🔗 Share", "url": f"https://t.me/share/url?url={url}&text={anime.title}"}],
        ]
    }


def render_episode_caption(anime: Anime, episode: Episode) -> str:
    return (
        f"🎬 <b>{_escape(anime.title)}</b> — Episode {episode.number}\n"
        f"<i>{_escape(episode.title)}</i>\n\n"
        f"{_escape(episode.description)[:500]}\n\n"
        f"📺 <b>{anime.episodes_total}</b> episodes • ⭐ {anime.rating:.1f}/10"
    )


async def publish_post(db: AsyncSession, post: ChannelPost) -> ChannelPost:
    channel = await db.get(Channel, post.channel_id)
    if channel is None:
        post.status = "failed"
        post.error = "Channel deleted"
        await db.commit()
        return post

    try:
        if post.kind == "episode" and post.episode_id:
            episode = await db.get(Episode, post.episode_id)
            anime = await db.get(Anime, post.anime_id) if post.anime_id else None
            if not episode or not anime:
                raise RuntimeError("Episode or anime missing")
            caption = render_episode_caption(anime, episode)
            image = episode.thumbnail_url or anime.cover_url or anime.poster_url
            markup = anime_markup(anime)
        else:
            anime = await db.get(Anime, post.anime_id) if post.anime_id else None
            if not anime:
                raise RuntimeError("Anime missing")
            caption = render_anime_caption(anime)
            image = anime.cover_url or anime.poster_url
            markup = anime_markup(anime)

        if image and image.startswith("/"):
            image = settings.backend_url.rstrip("/") + image
        if image and image.startswith("http"):
            message = await telegram.send_photo(channel.chat_id, image, caption, markup)
        else:
            message = await telegram.send_message(channel.chat_id, caption, markup)

        post.message_id = message.get("message_id")
        post.status = "sent"
        post.sent_at = datetime.now(UTC)
        post.error = None
    except Exception as exc:  # noqa: BLE001 - record any bot api failure
        log.exception("Channel post failed")
        post.status = "failed"
        post.error = str(exc)[:900]
    await db.commit()
    return post


async def schedule_anime(db: AsyncSession, anime: Anime, channel_ids: list[int],
                         when: datetime | None = None) -> list[ChannelPost]:
    """Queue an anime post for channels, skipping duplicates that are pending or sent."""
    posts: list[ChannelPost] = []
    for channel_id in channel_ids:
        channel = await db.get(Channel, channel_id)
        if channel is None or not channel.is_active:
            continue
        existing = await db.execute(
            select(ChannelPost).where(
                ChannelPost.anime_id == anime.id,
                ChannelPost.channel_id == channel.id,
                ChannelPost.kind == "anime",
                ChannelPost.status.in_(["scheduled", "sent"]),
            )
        )
        if existing.scalars().first():
            continue
        post = ChannelPost(
            anime_id=anime.id,
            channel_id=channel.id,
            kind="anime",
            status="scheduled" if when else "queued",
            scheduled_at=when or datetime.now(UTC),
        )
        db.add(post)
        posts.append(post)
    await db.commit()
    for post in posts:
        await db.refresh(post)
    return posts


async def publish_due(db: AsyncSession) -> int:
    now = datetime.now(UTC)
    rows = await db.execute(
        select(ChannelPost).where(
            ChannelPost.status.in_(["scheduled", "queued"]),
            ChannelPost.scheduled_at <= now,
        ).order_by(ChannelPost.scheduled_at).limit(20)
    )
    due = list(rows.scalars())
    for post in due:
        post.status = "sending"
        await db.commit()
        await publish_post(db, post)
    return len(due)


async def announce_episode(db: AsyncSession, anime: Anime, episode: Episode) -> None:
    """Send an episode announcement to every channel with auto_post enabled."""
    rows = await db.execute(select(Channel).where(Channel.auto_post.is_(True), Channel.is_active.is_(True)))
    for channel in rows.scalars():
        post = ChannelPost(anime_id=anime.id, episode_id=episode.id, channel_id=channel.id,
                           kind="episode", status="queued", scheduled_at=datetime.now(UTC))
        db.add(post)
        await db.commit()
        await db.refresh(post)
        await publish_post(db, post)

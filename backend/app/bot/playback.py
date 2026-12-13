"""Deliver Telegram-hosted videos to users by file_id."""
from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.types import CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.bot import admin_keyboards
from app.bot.keyboards import has_public_miniapp, miniapp_url
from app.core.logging import get_logger
from app.i18n import normalize_language, t
from app.models import Anime, Episode

log = get_logger(__name__)
router = Router(name="playback")


def _escape(text: str | None) -> str:
    return (text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def episode_caption(anime: Anime, episode: Episode, lang: str | None = "uz") -> str:
    lines = [
        f"🎬 <b>{_escape(anime.title)}</b>",
        t(lang, "ep_n", number=episode.number, title=_escape(episode.title)),
    ]
    if episode.description:
        lines += ["", _escape(episode.description)[:600]]
    minutes = episode.telegram_duration // 60 if episode.telegram_duration else episode.duration
    lines += ["", f"{t(lang, 'ep_minutes', minutes=minutes)} • ⭐ {anime.rating:.1f}/10"]
    return "\n".join(lines)


def episode_markup(anime: Anime, lang: str | None = "uz") -> dict | None:
    """App and share buttons. Telegram rejects localhost URLs, so skip them until the app is public."""
    if not has_public_miniapp():
        return None
    url = miniapp_url(anime.slug)
    return {
        "inline_keyboard": [
            [{"text": t(lang, "ep_open_app"), "url": url}],
            [{"text": t(lang, "ep_share"),
              "url": f"https://t.me/share/url?url={url}&text={_escape(anime.title)}"}],
        ]
    }


async def send_episode_video(bot: Bot, chat_id: int, episode: Episode, anime: Anime,
                             lang: str | None = "uz") -> bool:
    """Send the stored video/document by file_id. Returns True on success."""
    if not episode.telegram_file_id:
        await bot.send_message(chat_id, t(lang, "ep_missing"))
        return False

    caption = episode_caption(anime, episode, lang)
    markup = episode_markup(anime, lang)
    try:
        if episode.telegram_media_kind == "document":
            await bot.send_document(chat_id, episode.telegram_file_id, caption=caption,
                                    parse_mode="HTML", reply_markup=markup)
        else:
            try:
                await bot.send_video(
                    chat_id,
                    episode.telegram_file_id,
                    caption=caption,
                    parse_mode="HTML",
                    reply_markup=markup,
                    supports_streaming=True,
                    duration=episode.telegram_duration or None,
                    width=episode.telegram_width,
                    height=episode.telegram_height,
                )
            except TelegramBadRequest as exc:
                # Very large videos may be refused as video; the same file_id works as a document.
                if "too big" not in str(exc).lower():
                    raise
                log.info("Video %s too big for sendVideo, retrying as document", episode.id)
                await bot.send_document(chat_id, episode.telegram_file_id, caption=caption,
                                        parse_mode="HTML", reply_markup=markup)
        return True
    except TelegramForbiddenError:
        log.info("User %s blocked the bot", chat_id)
        return False
    except TelegramBadRequest as exc:
        log.warning("Sending episode %s failed: %s", episode.id, exc)
        await bot.send_message(
            chat_id,
            t(lang, "ep_failed_title") + "\n\n" + t(lang, "ep_failed_body"),
        )
        return False
    except Exception:  # noqa: BLE001
        log.exception("Unexpected error sending episode %s", episode.id)
        await bot.send_message(chat_id, t(lang, "ep_error"))
        return False


async def send_episode_by_id(bot: Bot, chat_id: int, episode_id: int, db: AsyncSession,
                             lang: str | None = "uz") -> bool:
    episode = (await db.execute(
        select(Episode).where(Episode.id == episode_id)
        .options(selectinload(Episode.anime))
    )).scalars().first()
    if episode is None or episode.anime is None:
        await bot.send_message(chat_id, t(lang, "ep_not_found"))
        return False
    return await send_episode_video(bot, chat_id, episode, episode.anime, lang)


@router.callback_query(F.data.startswith("epv:"))
async def cb_play_episode(callback: CallbackQuery, bot: Bot, db_session: AsyncSession, db_user):
    lang = normalize_language(getattr(db_user, "language", None))
    episode_id = int(callback.data.split(":")[1])
    await callback.answer(t(lang, "ep_sending"))
    await send_episode_by_id(bot, callback.from_user.id, episode_id, db_session, lang)


@router.callback_query(F.data.startswith("eps:"))
async def cb_episode_list(callback: CallbackQuery, db_session: AsyncSession, db_user):
    lang = normalize_language(getattr(db_user, "language", None))
    _, anime_raw, page_raw = callback.data.split(":")
    anime_id, page = int(anime_raw), int(page_raw)
    anime = await db_session.get(Anime, anime_id)
    if anime is None:
        await callback.answer(t(lang, "anime_not_found"), show_alert=True)
        return
    rows = await db_session.execute(
        select(Episode).where(Episode.anime_id == anime_id, Episode.is_published.is_(True)).order_by(Episode.number)
    )
    episodes = list(rows.scalars())
    await callback.answer()
    if not episodes:
        await callback.message.edit_text(
            f"📺 <b>{_escape(anime.title)}</b>\n\n{t(lang, 'eps_empty')}",
            reply_markup={"inline_keyboard": [[{"text": t(lang, "btn_anime"),
                                                "callback_data": f"anime:{anime.id}:0"}]]},
        )
        return
    per_page = 8
    pages = (len(episodes) + per_page - 1) // per_page
    page = max(0, min(page, pages - 1))
    chunk = episodes[page * per_page:(page + 1) * per_page]
    await callback.message.edit_text(
        t(lang, "eps_title", title=_escape(anime.title)) + "\n\n" + t(lang, "eps_hint"),
        reply_markup=admin_keyboards.episode_list(anime.id, chunk, page, pages),
    )

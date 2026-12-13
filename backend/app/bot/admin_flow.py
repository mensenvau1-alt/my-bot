"""Admin upload flow: step-by-step anime form + Telegram video intake.

Videos are never downloaded or re-uploaded. Only the Telegram file_id and its
metadata are stored, and the bot sends the video again by that id.
"""
from __future__ import annotations

import uuid
from io import BytesIO
from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from PIL import Image
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot import admin_keyboards
from app.bot.media import extract_media
from app.core.config import settings
from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.models import Anime, Episode, Genre, UploadSession, User
from app.services import episodes as episode_service
from app.services.anime_utils import unique_slug
from app.services.episodes import human_size
from app.services.logging import write_log

log = get_logger(__name__)
router = Router(name="admin_flow")

TOTAL_STEPS = 7


class AnimeForm(StatesGroup):
    title = State()
    alt_title = State()
    description = State()
    year = State()
    rating = State()
    status = State()
    genres = State()
    poster = State()


class UploadFlow(StatesGroup):
    waiting_video = State()
    waiting_number = State()


def is_admin(tg_id: int, db_user: User | None) -> bool:
    return bool(db_user and (db_user.is_admin or tg_id in settings.superadmins))


async def _deny(event: Message | CallbackQuery) -> None:
    text = "⛔ Bu bo'lim faqat administratorlar uchun."
    if isinstance(event, CallbackQuery):
        await event.answer(text, show_alert=True)
    else:
        await event.answer(text)


def _step(data: dict, index: int, title: str) -> str:
    return f"<b>{index}/{TOTAL_STEPS}. {title}</b>"


# ------------------------------------------------------------------ entry ----
@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext, db_user: User):
    if not is_admin(message.from_user.id, db_user):
        await _deny(message)
        return
    await state.clear()
    await message.answer(
        "🛠 <b>Admin panel</b>\n\nAnime qo'shing yoki mavjud animega qism yuklang.",
        reply_markup=admin_keyboards.admin_menu(),
    )


@router.callback_query(F.data == "adm:menu")
async def cb_admin_menu(callback: CallbackQuery, state: FSMContext, db_user: User):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    await state.clear()
    await callback.answer()
    await callback.message.edit_text(
        "🛠 <b>Admin panel</b>\n\nAnime qo'shing yoki mavjud animega qism yuklang.",
        reply_markup=admin_keyboards.admin_menu(),
    )


@router.callback_query(F.data == "adm:stats")
async def cb_admin_stats(callback: CallbackQuery, db_user: User, db_session: AsyncSession):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    users = (await db_session.execute(select(func.count(User.id)))).scalar_one()
    anime_count = (await db_session.execute(select(func.count(Anime.id)))).scalar_one()
    episode_count = (await db_session.execute(select(func.count(Episode.id)))).scalar_one()
    telegram_videos = (
        await db_session.execute(select(func.count(Episode.id)).where(Episode.telegram_file_id.is_not(None)))
    ).scalar_one()
    await callback.answer()
    await callback.message.edit_text(
        "📊 <b>Statistika</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{users}</b>\n"
        f"🎬 Anime: <b>{anime_count}</b>\n"
        f"📺 Qismlar: <b>{episode_count}</b>\n"
        f"📱 Telegram videolar: <b>{telegram_videos}</b>\n"
        f"💾 Video chegarasi: <b>{settings.video_limit_mb} MB</b>"
        + (" (Local Bot API)" if settings.telegram_local_api_url else " (cloud Bot API)"),
        reply_markup=admin_keyboards.admin_menu(),
    )


# ---------------------------------------------------------- add anime form --
@router.callback_query(F.data == "adm:add")
async def cb_start_form(callback: CallbackQuery, state: FSMContext, db_user: User):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    await state.clear()
    await state.set_state(AnimeForm.title)
    await state.update_data(selected_genres=[])
    await callback.answer()
    await callback.message.answer(
        _step({}, 1, "Anime nomini yuboring") + "\n\n<i>Masalan: Crimson Blade: Akari</i>",
        reply_markup=admin_keyboards.cancel_only(),
    )


@router.message(AnimeForm.title)
async def form_title(message: Message, state: FSMContext, db_user: User):
    if not is_admin(message.from_user.id, db_user):
        return
    title = (message.text or "").strip()
    if len(title) < 2:
        await message.answer("Nom kamida 2 ta belgidan iborat bo'lishi kerak.")
        return
    await state.update_data(title=title[:200])
    await state.set_state(AnimeForm.alt_title)
    await message.answer(
        _step({}, 2, "Muqobil nom (ixtiyoriy)") + "\n\nO'tkazib yuborish uchun <code>/skip</code> yuboring.",
        reply_markup=admin_keyboards.cancel_only(),
    )


@router.message(AnimeForm.alt_title)
async def form_alt_title(message: Message, state: FSMContext, db_user: User):
    if not is_admin(message.from_user.id, db_user):
        return
    value = (message.text or "").strip()
    await state.update_data(alt_title=None if value.lower() in {"/skip", "skip", "-"} else value[:200])
    await state.set_state(AnimeForm.description)
    await message.answer(
        _step({}, 3, "Qisqa tavsif") + "\n\nO'tkazib yuborish uchun <code>/skip</code> yuboring.",
        reply_markup=admin_keyboards.cancel_only(),
    )


@router.message(AnimeForm.description)
async def form_description(message: Message, state: FSMContext, db_user: User):
    if not is_admin(message.from_user.id, db_user):
        return
    value = (message.text or "").strip()
    await state.update_data(description="" if value.lower() in {"/skip", "skip"} else value[:4000])
    await state.set_state(AnimeForm.year)
    await message.answer(
        _step({}, 4, "Chiqish yili") + "\n\nMasalan: <code>2025</code>",
        reply_markup=admin_keyboards.cancel_only(),
    )


@router.message(AnimeForm.year)
async def form_year(message: Message, state: FSMContext, db_user: User):
    if not is_admin(message.from_user.id, db_user):
        return
    raw = (message.text or "").strip()
    if not raw.isdigit() or not (1960 <= int(raw) <= 2100):
        await message.answer("Yil 1960 va 2100 orasida bo'lishi kerak. Qayta yuboring.")
        return
    await state.update_data(year=int(raw))
    await state.set_state(AnimeForm.rating)
    await message.answer(
        _step({}, 5, "Reyting (0–10)") + "\n\nMasalan: <code>8.5</code>. O'tkazib yuborish: <code>/skip</code>",
        reply_markup=admin_keyboards.cancel_only(),
    )


@router.message(AnimeForm.rating)
async def form_rating(message: Message, state: FSMContext, db_user: User):
    if not is_admin(message.from_user.id, db_user):
        return
    raw = (message.text or "").strip().replace(",", ".")
    if raw.lower() in {"/skip", "skip"}:
        rating = 0.0
    else:
        try:
            rating = float(raw)
        except ValueError:
            await message.answer("Son kiriting, masalan 8.5.")
            return
        if not 0 <= rating <= 10:
            await message.answer("Reyting 0 va 10 orasida bo'lishi kerak.")
            return
    await state.update_data(rating=rating)
    await state.set_state(AnimeForm.status)
    await message.answer(_step({}, 6, "Holatini tanlang"), reply_markup=admin_keyboards.status_choices())


@router.callback_query(AnimeForm.status, F.data.startswith("af:status:"))
async def form_status(callback: CallbackQuery, state: FSMContext, db_user: User, db_session: AsyncSession):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    status_value = callback.data.split(":")[2]
    if status_value not in {"ongoing", "completed", "upcoming"}:
        await callback.answer("Noto'g'ri holat", show_alert=True)
        return
    await state.update_data(status=status_value)
    await state.set_state(AnimeForm.genres)
    genres = list((await db_session.execute(select(Genre).order_by(Genre.name))).scalars())
    selected = set((await state.get_data()).get("selected_genres", []))
    await callback.answer()
    await callback.message.edit_text(
        _step({}, 7, "Janrlarni tanlang") + "\n\nBir nechta janr tanlashingiz mumkin.",
        reply_markup=admin_keyboards.genres_choices(genres, selected),
    )


@router.callback_query(AnimeForm.genres, F.data.startswith("af:g:"))
async def form_toggle_genre(callback: CallbackQuery, state: FSMContext, db_user: User, db_session: AsyncSession):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    genre_id = int(callback.data.split(":")[2])
    selected = set((await state.get_data()).get("selected_genres", []))
    selected.symmetric_difference_update({genre_id})
    await state.update_data(selected_genres=sorted(selected))
    genres = list((await db_session.execute(select(Genre).order_by(Genre.name))).scalars())
    await callback.answer("Tanlandi" if genre_id in selected else "Bekor qilindi")
    await callback.message.edit_reply_markup(reply_markup=admin_keyboards.genres_choices(genres, selected))


@router.callback_query(AnimeForm.genres, F.data == "af:gdone")
async def form_genres_done(callback: CallbackQuery, state: FSMContext, db_user: User):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    await state.set_state(AnimeForm.poster)
    await callback.answer()
    await callback.message.edit_text(
        "<b>Poster (ixtiyoriy)</b>\n\nRasm yuboring yoki o'tkazib yuboring.\n"
        "<i>Rasm Mini App va kanal postlarida ko'rinadi.</i>",
        reply_markup=admin_keyboards.poster_step(),
    )


@router.callback_query(AnimeForm.poster, F.data == "af:postskip")
async def form_skip_poster(callback: CallbackQuery, state: FSMContext, db_user: User, db_session: AsyncSession):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    await callback.answer()
    await _create_anime_and_start_upload(callback.message, state, db_session, callback.from_user.id, None)


@router.message(AnimeForm.poster, F.photo)
async def form_poster(message: Message, state: FSMContext, db_user: User, db_session: AsyncSession, bot: Bot):
    if not is_admin(message.from_user.id, db_user):
        return
    photo = message.photo[-1]
    if photo.file_size and photo.file_size > settings.max_upload_mb * 1024 * 1024:
        await message.answer(f"Poster {settings.max_upload_mb} MB dan kichik bo'lishi kerak.")
        return
    try:
        buffer = await bot.download(photo, destination=BytesIO())
        buffer.seek(0)
        image = Image.open(buffer).convert("RGB")
        image.thumbnail((800, 1200))
        folder = Path(settings.upload_dir) / "posters"
        folder.mkdir(parents=True, exist_ok=True)
        name = f"{uuid.uuid4().hex}.jpg"
        image.save(folder / name, "JPEG", quality=86, optimize=True)
        poster_url = f"/uploads/posters/{name}"
    except Exception:  # noqa: BLE001 - invalid image or download error
        log.exception("Poster upload failed in bot")
        await message.answer("Rasmni saqlab bo'lmadi. Boshqa rasm yuboring yoki /cancel bosing.")
        return
    await _create_anime_and_start_upload(message, state, db_session, message.from_user.id, poster_url)


@router.message(AnimeForm.poster)
async def form_poster_other(message: Message, db_user: User):
    if not is_admin(message.from_user.id, db_user):
        return
    await message.answer("Rasm yuboring yoki “Poster yo'q” tugmasini bosing.",
                         reply_markup=admin_keyboards.poster_step())


async def _create_anime_and_start_upload(message: Message, state: FSMContext, db: AsyncSession,
                                         admin_tg_id: int, poster_url: str | None) -> None:
    data = await state.get_data()
    if not data.get("title"):
        await state.clear()
        await message.answer("Ma'lumotlar yo'qoldi. /admin dan qaytadan boshlang.")
        return

    genre_ids = data.get("selected_genres", [])
    genres = list((await db.execute(select(Genre).where(Genre.id.in_(genre_ids)))).scalars()) if genre_ids else []
    anime = Anime(
        slug=await unique_slug(db, data["title"]),
        title=data["title"],
        alt_title=data.get("alt_title"),
        description=data.get("description", ""),
        poster_url=poster_url,
        cover_url=poster_url,
        year=data.get("year", 2024),
        rating=data.get("rating", 0.0),
        status=data.get("status", "ongoing"),
        is_published=True,
        genres=genres,
    )
    db.add(anime)
    await db.commit()
    await db.refresh(anime)

    session = UploadSession(
        admin_telegram_id=admin_tg_id,
        anime_id=anime.id,
        status="active",
        next_number=await episode_service.next_number(db, anime.id, 1),
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)

    await write_log(db, "info", "bot", f"Admin {admin_tg_id} created anime {anime.title} via bot")

    await state.set_state(UploadFlow.waiting_video)
    await state.update_data(anime_id=anime.id, session_id=session.id)
    await message.answer(
        f"✅ <b>{anime.title}</b> yaratildi.\n\n"
        f"🎞 Endi <b>{session.next_number}-qism</b> videosini yuboring.\n\n"
        "• Videoni to'g'ridan-to'g'ri yuboring, yoki\n"
        "• boshqa kanaldan shu botga forward qiling.\n\n"
        f"<i>Chegara: {settings.video_limit_mb} MB. Video serverga yuklanmaydi — Telegram file_id saqlanadi.</i>",
        reply_markup=admin_keyboards.cancel_only(),
    )


# ------------------------------------------------------- upload episodes ----
@router.callback_query(F.data == "adm:episodes")
async def cb_choose_anime(callback: CallbackQuery, db_user: User, db_session: AsyncSession):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    rows = await db_session.execute(select(Anime).order_by(Anime.created_at.desc()).limit(12))
    anime_list = list(rows.scalars())
    await callback.answer()
    if not anime_list:
        await callback.message.edit_text("Hozircha anime yo'q. Avval anime qo'shing.",
                                         reply_markup=admin_keyboards.admin_menu())
        return
    await callback.message.edit_text(
        "🎞 Qaysi animega qism yuklaymiz?",
        reply_markup=admin_keyboards.anime_picker(anime_list),
    )


@router.callback_query(F.data.startswith("adm:pick:"))
async def cb_pick_anime(callback: CallbackQuery, state: FSMContext, db_user: User, db_session: AsyncSession):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    anime_id = int(callback.data.split(":")[2])
    anime = await db_session.get(Anime, anime_id)
    if anime is None:
        await callback.answer("Anime topilmadi", show_alert=True)
        return

    open_session = (await db_session.execute(
        select(UploadSession)
        .where(UploadSession.admin_telegram_id == callback.from_user.id,
               UploadSession.anime_id == anime.id,
               UploadSession.status.in_(["active", "paused"]))
        .order_by(UploadSession.updated_at.desc())
    )).scalars().first()
    if open_session is None:
        open_session = UploadSession(
            admin_telegram_id=callback.from_user.id,
            anime_id=anime.id,
            status="active",
            next_number=await episode_service.next_number(db_session, anime.id, 1),
        )
        db_session.add(open_session)
        await db_session.commit()
        await db_session.refresh(open_session)
    else:
        open_session.status = "active"
        await db_session.commit()

    await state.set_state(UploadFlow.waiting_video)
    await state.update_data(anime_id=anime.id, session_id=open_session.id)
    await callback.answer()
    await callback.message.edit_text(
        f"🎬 <b>{anime.title}</b>\n\n"
        f"Keyingi qism: <b>{open_session.next_number}-qism</b>\n\n"
        "Video yuboring yoki boshqa kanaldan forward qiling.\n"
        f"<i>Chegara: {settings.video_limit_mb} MB. Fayl serverga saqlanmaydi.</i>",
        reply_markup=admin_keyboards.cancel_only(),
    )


@router.message(UploadFlow.waiting_video)
async def upload_video(message: Message, state: FSMContext, db_user: User, db_session: AsyncSession):
    if not is_admin(message.from_user.id, db_user):
        return
    data = await state.get_data()
    anime_id = data.get("anime_id")
    session_id = data.get("session_id")
    if not anime_id or not session_id:
        await state.clear()
        await message.answer("Yuklash jarayoni topilmadi. /admin → “Qismlarni yuklash” dan qayta boshlang.")
        return

    session = await db_session.get(UploadSession, session_id)
    anime = await db_session.get(Anime, anime_id)
    if session is None or anime is None:
        await state.clear()
        await message.answer("Anime yoki yuklash jarayoni o'chirilgan. /admin dan qayta boshlang.")
        return
    if session.status == "finished":
        await state.clear()
        await message.answer("Bu yuklash yakunlangan. /admin → “Qismlarni yuklash” dan yangisini boshlang.")
        return

    media, error = extract_media(message)
    if error or media is None:
        await message.answer(error or "Video topilmadi.", reply_markup=admin_keyboards.cancel_only())
        return

    episode, duplicate = await episode_service.save_telegram_episode(
        db_session,
        anime,
        media,
        number=session.next_number,
        title=f"{session.next_number}-qism",
        description=(message.caption or "").strip()[:2000] or None,
        uploaded_by=message.from_user.id,
    )

    session.next_number = episode.number + 1
    session.uploaded_count += 1
    session.status = "active"
    await db_session.commit()

    warning = ""
    if duplicate is not None:
        warning = (
            f"\n\n⚠️ <b>{duplicate}-qism allaqachon mavjud edi.</b>\n"
            f"Bu video <b>{episode.number}-qism</b> sifatida saqlandi. "
            "Raqamni “🔢 Raqamni o'zgartirish” tugmasi bilan tuzatishingiz mumkin."
        )

    await message.answer(
        f"✅ <b>{episode.number}-qism saqlandi</b>\n\n"
        f"🎬 {anime.title}\n"
        f"📁 {(media.file_name or 'video')[:80]}\n"
        f"💾 {human_size(media.file_size)}\n"
        f"⏱ {(episode.telegram_duration // 60) if episode.telegram_duration else episode.duration} daqiqa\n"
        f"🆔 <code>{media.file_unique_id}</code>\n\n"
        f"📱 Video Telegram serverida. Serverga yuklanmadi."
        f"{warning}\n\n"
        f"Keyingi qism: <b>{session.next_number}-qism</b> yoki tugmalardan foydalaning.",
        reply_markup=admin_keyboards.after_episode_saved(anime.id),
    )


# --------------------------------------------------------- upload controls --
@router.callback_query(UploadFlow.waiting_video, F.data == "up:more")
@router.callback_query(UploadFlow.waiting_number, F.data == "up:more")
async def cb_more(callback: CallbackQuery, state: FSMContext, db_user: User, db_session: AsyncSession):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    data = await state.get_data()
    session = await db_session.get(UploadSession, data.get("session_id", 0))
    if session is None:
        await callback.answer("Jarayon topilmadi", show_alert=True)
        return
    await state.set_state(UploadFlow.waiting_video)
    await callback.answer()
    await callback.message.edit_text(
        f"🎞 Keyingi qism: <b>{session.next_number}-qism</b>\n\nVideo yuboring yoki forward qiling.",
        reply_markup=admin_keyboards.cancel_only(),
    )


@router.callback_query(UploadFlow.waiting_video, F.data == "up:number")
@router.callback_query(UploadFlow.waiting_number, F.data == "up:number")
async def cb_change_number(callback: CallbackQuery, state: FSMContext, db_user: User, db_session: AsyncSession):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    data = await state.get_data()
    session = await db_session.get(UploadSession, data.get("session_id", 0))
    next_num = session.next_number if session else 1
    await state.set_state(UploadFlow.waiting_number)
    await callback.answer()
    await callback.message.edit_text(
        f"🔢 <b>Qism raqamini kiriting</b>\n\nHozirgi keyingi raqam: <b>{next_num}</b>.\n"
        "Masalan: <code>3</code>",
        reply_markup=admin_keyboards.cancel_only(),
    )


@router.message(UploadFlow.waiting_number)
async def upload_set_number(message: Message, state: FSMContext, db_user: User, db_session: AsyncSession):
    if not is_admin(message.from_user.id, db_user):
        return
    raw = (message.text or "").strip()
    if not raw.isdigit() or not (1 <= int(raw) <= 5000):
        await message.answer("Raqam 1 va 5000 orasida bo'lishi kerak.")
        return
    number = int(raw)
    data = await state.get_data()
    session = await db_session.get(UploadSession, data.get("session_id", 0))
    anime_id = data.get("anime_id")
    if session is None or not anime_id:
        await state.clear()
        await message.answer("Jarayon topilmadi. /admin dan qayta boshlang.")
        return
    numbers = await episode_service.existing_numbers(db_session, anime_id)
    if number in numbers:
        await message.answer(
            f"⚠️ <b>{number}-qism allaqachon mavjud.</b>\nBoshqa raqam yuboring yoki /cancel bosing."
        )
        return
    session.next_number = number
    await db_session.commit()
    await state.set_state(UploadFlow.waiting_video)
    await message.answer(
        f"✅ Keyingi qism raqami: <b>{number}</b>.\nEndi video yuboring.",
        reply_markup=admin_keyboards.cancel_only(),
    )


@router.callback_query(F.data == "up:finish")
async def cb_finish(callback: CallbackQuery, state: FSMContext, db_user: User, db_session: AsyncSession):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    data = await state.get_data()
    session = await db_session.get(UploadSession, data.get("session_id", 0))
    anime = await db_session.get(Anime, data.get("anime_id", 0)) if data.get("anime_id") else None
    if session is not None:
        session.status = "finished"
        await db_session.commit()
    await state.clear()
    await callback.answer()
    title = anime.title if anime else "Anime"
    count = session.uploaded_count if session else 0
    await callback.message.edit_text(
        f"🎉 <b>Yuklash tugadi</b>\n\n🎬 {title}\n📺 Bu jarayonda qo'shilgan qismlar: <b>{count}</b>\n\n"
        "Mini Appda epizodlar darhol ko'rinadi. Botda “📺 Qismlar” tugmasi orqali tomosha qilish mumkin.",
        reply_markup=admin_keyboards.admin_menu(),
    )


@router.callback_query(F.data == "up:cancel")
async def cb_cancel_upload(callback: CallbackQuery, state: FSMContext, db_user: User, db_session: AsyncSession):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    data = await state.get_data()
    session = await db_session.get(UploadSession, data.get("session_id", 0)) if data.get("session_id") else None
    if session is not None and session.status != "finished":
        session.status = "paused"
        await db_session.commit()
    await state.clear()
    await callback.answer("Bekor qilindi")
    await callback.message.edit_text(
        "⏸ Yuklash to'xtatildi.\n\nKeyinroq <b>/admin → “Qismlarni yuklash”</b> yoki "
        "“Yuklash jarayonlari” orqali davom ettirishingiz mumkin.",
        reply_markup=admin_keyboards.admin_menu(),
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext, db_user: User, db_session: AsyncSession):
    if not is_admin(message.from_user.id, db_user):
        return
    data = await state.get_data()
    if data.get("session_id"):
        session = await db_session.get(UploadSession, data["session_id"])
        if session is not None and session.status != "finished":
            session.status = "paused"
            await db_session.commit()
    await state.clear()
    await message.answer(
        "⏸ Jarayon bekor qilindi va saqlandi. /admin orqali davom ettirish mumkin.",
        reply_markup=admin_keyboards.admin_menu(),
    )


# ----------------------------------------------------------------- resume ----
@router.callback_query(F.data == "adm:sessions")
async def cb_sessions(callback: CallbackQuery, db_user: User, db_session: AsyncSession):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    rows = await db_session.execute(
        select(UploadSession)
        .where(UploadSession.admin_telegram_id == callback.from_user.id,
               UploadSession.status.in_(["active", "paused"]))
        .order_by(UploadSession.updated_at.desc())
        .limit(10)
    )
    sessions = list(rows.scalars())
    await callback.answer()
    if not sessions:
        await callback.message.edit_text("Faol yuklash jarayoni yo'q.", reply_markup=admin_keyboards.admin_menu())
        return
    items = [{"id": s.id, "title": s.anime.title if s.anime else f"Anime #{s.anime_id}",
              "uploaded": s.uploaded_count} for s in sessions]
    await callback.message.edit_text(
        "⏸ <b>Yuklash jarayonlari</b>\n\nDavom ettirish uchun tanlang.",
        reply_markup=admin_keyboards.sessions_list(items),
    )


@router.callback_query(F.data.startswith("adm:resume:"))
async def cb_resume(callback: CallbackQuery, state: FSMContext, db_user: User, db_session: AsyncSession):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    session_id = int(callback.data.split(":")[-1])
    session = await db_session.get(UploadSession, session_id)
    if session is None or session.admin_telegram_id != callback.from_user.id:
        await callback.answer("Jarayon topilmadi", show_alert=True)
        return
    if session.status == "finished":
        await callback.answer("Bu jarayon yakunlangan", show_alert=True)
        return
    session.status = "active"
    await db_session.commit()
    await state.set_state(UploadFlow.waiting_video)
    await state.update_data(anime_id=session.anime_id, session_id=session.id)
    anime = await db_session.get(Anime, session.anime_id)
    await callback.answer("Davom etamiz")
    await callback.message.edit_text(
        f"▶️ <b>{anime.title if anime else 'Anime'}</b> — davom etamiz.\n\n"
        f"Keyingi qism: <b>{session.next_number}-qism</b>. Video yuboring.",
        reply_markup=admin_keyboards.cancel_only(),
    )


@router.callback_query(F.data == "adm:list")
async def cb_anime_list(callback: CallbackQuery, db_user: User, db_session: AsyncSession):
    if not is_admin(callback.from_user.id, db_user):
        await _deny(callback)
        return
    rows = await db_session.execute(select(Anime).order_by(Anime.created_at.desc()).limit(12))
    anime_list = list(rows.scalars())
    total = (await db_session.execute(select(func.count(Anime.id)))).scalar_one()
    await callback.answer()
    await callback.message.edit_text(
        f"📚 <b>Anime ro'yxati</b> ({total} ta)\n\nQism yuklash uchun animeni tanlang.",
        reply_markup=admin_keyboards.anime_picker(anime_list),
    )

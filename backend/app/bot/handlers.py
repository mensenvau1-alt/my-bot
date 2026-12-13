"""Telegram bot handlers: catalog, search, favorites, profile, referrals, subscriptions."""
from __future__ import annotations

from datetime import UTC, datetime

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload

from app.bot import keyboards
from app.core.config import settings
from app.db.session import SessionLocal
from app.i18n import dubbing_label, normalize_language, status_label, t
from app.models import Anime, AnimeView, Episode, Favorite, Genre, Notification, User
from app.bot import playback
from app.services.episodes import parse_episode_start
from app.services import referral as referral_service
from app.services import subscription as subscription_service
from app.services.settings import get_setting

router = Router(name="main")
PAGE_SIZE = 5


class SearchFlow(StatesGroup):
    waiting_name = State()


def _escape(text: str | None) -> str:
    return (text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def lang_of(user: User | None) -> str:
    """Interface language of a user; Uzbek until the user picks one."""
    return normalize_language(user.language if user is not None else None)


def _anime_line(anime: Anime, lang: str) -> str:
    star = "🟢" if anime.status == "ongoing" else "🔵" if anime.status == "completed" else "🟠"
    return (f"<b>{_escape(anime.title)}</b> ({anime.year})\n"
            f"⭐ {anime.rating:.1f} • {star} {status_label(lang, anime.status)} • "
            f"📺 {anime.episodes_total} {t(lang, 'ep_short')}")


def _list_view(items: list[Anime], page: int, pages: int, prefix: str, title: str, lang: str):
    text = f"<b>{title}</b>\n\n" + "\n\n".join(_anime_line(a, lang) for a in items) if items else \
        f"<b>{title}</b>\n\n{t(lang, 'nothing_found')}"
    buttons = [(f"📺 {a.title[:40]}", f"anime:{a.id}:{page}") for a in items]
    return text, keyboards.list_keyboard(buttons, page, pages, prefix, lang)


async def _user_welcome(db, user: User, lang: str) -> str:
    bot_cfg = await get_setting(db, "bot")
    custom = bot_cfg.get("welcome_text") or ""
    base = (
        t(lang, "welcome_hello", app=settings.app_name, name=_escape(user.first_name)) + "\n\n"
        + t(lang, "welcome_lead") + "\n"
        + t(lang, "welcome_b1") + "\n"
        + t(lang, "welcome_b2") + "\n"
        + t(lang, "welcome_b3") + "\n"
        + t(lang, "welcome_b4") + "\n\n"
    )
    return base + (f"{_escape(custom)}\n\n" if custom else "") + t(lang, "welcome_pick")


async def _show_subscription(message: Message, db, user: User, lang: str) -> bool:
    enabled, subscribed, channels = await subscription_service.check_user(db, user.telegram_id)
    if enabled and not subscribed:
        await message.answer(
            t(lang, "sub_locked"),
            reply_markup=keyboards.subscribe_keyboard(channels, lang),
        )
        return False
    if enabled and subscribed and not user.is_verified:
        user.is_verified = True
        await db.commit()
    return True


def _is_admin(db_user: User, telegram_id: int) -> bool:
    return bool(db_user.is_admin or telegram_id in settings.superadmins)


async def _menu_markup(user: User, telegram_id: int, lang: str) -> dict:
    return keyboards.main_menu(lang, _is_admin(user, telegram_id))


# --------------------------------------------------------------- language ---
async def _ask_language(message: Message, lang: str | None = None):
    await message.answer(
        t(lang, "lang_choose"),
        reply_markup=keyboards.language_keyboard(None, prefix="lang"),
    )


@router.callback_query(F.data.startswith("lang:"))
async def callback_set_language(callback: CallbackQuery, db_session, db_user: User, state: FSMContext):
    code = callback.data.split(":", 1)[1]
    db_user.language = normalize_language(code)
    await db_session.commit()
    lang = lang_of(db_user)
    await callback.answer(t(lang, "lang_saved"))
    await state.clear()
    await callback.message.edit_text(
        await _user_welcome(db_session, db_user, lang),
        reply_markup=await _menu_markup(db_user, callback.from_user.id, lang),
    )


@router.callback_query(F.data.startswith("langset:"))
async def callback_language_keep(callback: CallbackQuery, db_session, db_user: User):
    code = callback.data.split(":", 1)[1]
    db_user.language = normalize_language(code)
    await db_session.commit()
    lang = lang_of(db_user)
    await callback.answer(t(lang, "lang_saved"))
    await show_language(callback, db_user, lang)


@router.callback_query(F.data == "lang")
@router.message(Command("language"))
async def show_language(event: Message | CallbackQuery, db_user: User, db_session):
    lang = lang_of(db_user)
    text = t(lang, "lang_title")
    markup = keyboards.language_keyboard(lang, prefix="langset")
    markup["inline_keyboard"].append([{"text": t(lang, "btn_back"), "callback_data": "menu"}])
    if isinstance(event, CallbackQuery):
        await event.answer()
        await event.message.edit_text(text, reply_markup=markup)
    else:
        await event.answer(text, reply_markup=markup)


# ------------------------------------------------------------------ start ---
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, db_user: User, db_session, bot: Bot):
    await state.clear()
    parts = (message.text or "").split(maxsplit=1)
    start_param = parts[1].strip() if len(parts) > 1 else None
    lang = lang_of(db_user)

    if db_user.language is None:
        # First open: ask for the interface language before anything else.
        await _ask_language(message, lang)
        return

    if not await _show_subscription(message, db_session, db_user, lang):
        return

    # Deep link from the Mini App / share button: send the episode video by file_id.
    episode_id = parse_episode_start(start_param)
    if episode_id is not None:
        await playback.send_episode_by_id(bot, message.from_user.id, episode_id, db_session, lang=lang)
        await message.answer(
            t(lang, "enjoy"),
            reply_markup=await _menu_markup(db_user, message.from_user.id, lang),
        )
        return

    text = await _user_welcome(db_session, db_user, lang)
    await message.answer(text, reply_markup=await _menu_markup(db_user, message.from_user.id, lang))


@router.message(Command("help"))
async def cmd_help(message: Message, db_user: User):
    lang = lang_of(db_user)
    await message.answer(t(lang, "help_text"), reply_markup=keyboards.back_menu(lang))


@router.message(Command("app"))
async def cmd_app(message: Message, db_user: User):
    lang = lang_of(db_user)
    if not keyboards.has_public_miniapp():
        await message.answer(t(lang, "app_unavailable"), reply_markup=keyboards.back_menu(lang))
        return
    await message.answer(
        t(lang, "app_open", app=settings.app_name),
        reply_markup={"inline_keyboard": [[{"text": t(lang, "open_mini_app"), "url": keyboards.miniapp_url()}]]},
    )


@router.callback_query(F.data == "menu")
async def callback_menu(callback: CallbackQuery, state: FSMContext, db_user: User, db_session):
    await state.clear()
    lang = lang_of(db_user)
    await callback.answer()
    await callback.message.answer(
        await _user_welcome(db_session, db_user, lang),
        reply_markup=await _menu_markup(db_user, callback.from_user.id, lang),
    )


@router.callback_query(F.data == "noop")
async def callback_noop(callback: CallbackQuery):
    await callback.answer()


# ------------------------------------------------------------------ search --
@router.callback_query(F.data == "search")
@router.message(Command("search"))
async def ask_search(event: Message | CallbackQuery, state: FSMContext, db_user: User):
    await state.set_state(SearchFlow.waiting_name)
    lang = lang_of(db_user)
    text = t(lang, "search_prompt")
    if isinstance(event, CallbackQuery):
        await event.answer()
        await event.message.answer(text, reply_markup=keyboards.back_menu(lang))
    else:
        await event.answer(text, reply_markup=keyboards.back_menu(lang))


@router.message(SearchFlow.waiting_name)
async def search_results(message: Message, state: FSMContext, db_session, db_user: User):
    lang = lang_of(db_user)
    query = (message.text or "").strip()
    if len(query) < 2:
        await message.answer(t(lang, "search_min"))
        return
    like = f"%{query}%"
    rows = await db_session.execute(
        select(Anime).where(Anime.is_published.is_(True),
                            or_(Anime.title.ilike(like), Anime.alt_title.ilike(like)))
        .order_by(Anime.rating.desc()).limit(50)
    )
    items = list(rows.scalars().unique())
    if not items:
        await message.answer(t(lang, "search_none", query=_escape(query)),
                             reply_markup=keyboards.back_menu(lang))
        return
    await state.update_data(query=query)
    await state.set_state(None)
    text, markup = _list_view(items[:PAGE_SIZE], 0, (len(items) + PAGE_SIZE - 1) // PAGE_SIZE,
                              "searchpage", t(lang, "search_results", query=_escape(query)), lang)
    await message.answer(text, reply_markup=markup)


@router.callback_query(F.data.startswith("searchpage:"))
async def search_page(callback: CallbackQuery, state: FSMContext, db_session, db_user: User):
    lang = lang_of(db_user)
    page = int(callback.data.split(":")[1])
    data = await state.get_data()
    query = data.get("query", "")
    like = f"%{query}%"
    rows = await db_session.execute(
        select(Anime).where(Anime.is_published.is_(True),
                            or_(Anime.title.ilike(like), Anime.alt_title.ilike(like)))
        .order_by(Anime.rating.desc()).limit(50)
    )
    items = list(rows.scalars().unique())
    pages = (len(items) + PAGE_SIZE - 1) // PAGE_SIZE
    page = max(0, min(page, pages - 1))
    text, markup = _list_view(items[page * PAGE_SIZE:(page + 1) * PAGE_SIZE], page, pages,
                              "searchpage", t(lang, "search_results", query=_escape(query)), lang)
    await callback.answer()
    await callback.message.edit_text(text, reply_markup=markup)


# ------------------------------------------------------------------ catalog --
@router.callback_query(F.data.startswith("catalog:"))
async def catalog_page(callback: CallbackQuery, db_session, db_user: User):
    lang = lang_of(db_user)
    page = int(callback.data.split(":")[1])
    total = (await db_session.execute(select(func.count(Anime.id)).where(Anime.is_published.is_(True)))).scalar_one()
    pages = max((total + PAGE_SIZE - 1) // PAGE_SIZE, 1)
    page = max(0, min(page, pages - 1))
    rows = await db_session.execute(
        select(Anime).where(Anime.is_published.is_(True))
        .order_by(Anime.views_count.desc()).offset(page * PAGE_SIZE).limit(PAGE_SIZE)
    )
    items = list(rows.scalars().unique())
    text, markup = _list_view(items, page, pages, "catalog", t(lang, "catalog_title", total=total), lang)
    await callback.answer()
    await callback.message.edit_text(text, reply_markup=markup)


async def _filtered_page(callback: CallbackQuery, db, prefix: str, title: str, page: int, condition, lang: str):
    total = (await db.execute(select(func.count(Anime.id)).where(Anime.is_published.is_(True), condition))).scalar_one()
    pages = max((total + PAGE_SIZE - 1) // PAGE_SIZE, 1)
    page = max(0, min(page, pages - 1))
    rows = await db.execute(
        select(Anime).where(Anime.is_published.is_(True), condition)
        .order_by(Anime.rating.desc()).offset(page * PAGE_SIZE).limit(PAGE_SIZE)
    )
    text, markup = _list_view(list(rows.scalars().unique()), page, pages, prefix, title, lang)
    await callback.answer()
    await callback.message.edit_text(text, reply_markup=markup)


@router.callback_query(F.data.startswith("genre:"))
async def genre_page(callback: CallbackQuery, db_session, db_user: User):
    lang = lang_of(db_user)
    _, slug, page_raw = callback.data.split(":")
    genre = (await db_session.execute(select(Genre).where(Genre.slug == slug))).scalar_one_or_none()
    if genre is None:
        await callback.answer(t(lang, "genre_not_found"), show_alert=True)
        return
    await _filtered_page(callback, db_session, f"genre:{slug}", f"🎭 {genre.name}", int(page_raw),
                         Anime.genres.any(Genre.id == genre.id), lang)


@router.callback_query(F.data.startswith("year:"))
async def year_page(callback: CallbackQuery, db_session, db_user: User):
    lang = lang_of(db_user)
    _, year, page_raw = callback.data.split(":")
    await _filtered_page(callback, db_session, f"year:{year}", t(lang, "anime_year", year=year), int(page_raw),
                         Anime.year == int(year), lang)


@router.callback_query(F.data.startswith("status:"))
async def status_page(callback: CallbackQuery, db_session, db_user: User):
    lang = lang_of(db_user)
    _, status_value, page_raw = callback.data.split(":")
    await _filtered_page(callback, db_session, f"status:{status_value}",
                         t(lang, "status_anime", status=status_label(lang, status_value)),
                         int(page_raw), Anime.status == status_value, lang)


@router.callback_query(F.data == "genres")
async def show_genres(callback: CallbackQuery, db_session, db_user: User):
    lang = lang_of(db_user)
    rows = await db_session.execute(select(Genre).order_by(Genre.name))
    genres = list(rows.scalars())
    buttons = [[{"text": f"{g.emoji or '🎭'} {g.name}", "callback_data": f"genre:{g.slug}:0"}]
               for g in genres]
    buttons.append([{"text": t(lang, "btn_main_menu"), "callback_data": "menu"}])
    await callback.answer()
    await callback.message.edit_text(t(lang, "choose_genre"), reply_markup={"inline_keyboard": buttons})


@router.callback_query(F.data == "years")
async def show_years(callback: CallbackQuery, db_session, db_user: User):
    lang = lang_of(db_user)
    years = list((await db_session.execute(
        select(Anime.year).where(Anime.is_published.is_(True)).distinct().order_by(Anime.year.desc())
    )).scalars())
    rows, chunk = [], []
    for year in years[:24]:
        chunk.append({"text": str(year), "callback_data": f"year:{year}:0"})
        if len(chunk) == 4:
            rows.append(chunk)
            chunk = []
    if chunk:
        rows.append(chunk)
    rows.append([{"text": t(lang, "btn_main_menu"), "callback_data": "menu"}])
    await callback.answer()
    await callback.message.edit_text(t(lang, "choose_year"), reply_markup={"inline_keyboard": rows})


@router.callback_query(F.data == "categories")
async def show_categories(callback: CallbackQuery, db_user: User):
    lang = lang_of(db_user)
    rows = [
        [{"text": t(lang, "status_upcoming"), "callback_data": "status:upcoming:0"}],
        [{"text": t(lang, "status_ongoing"), "callback_data": "status:ongoing:0"}],
        [{"text": t(lang, "status_completed"), "callback_data": "status:completed:0"}],
        [{"text": t(lang, "btn_main_menu"), "callback_data": "menu"}],
    ]
    await callback.answer()
    await callback.message.edit_text(t(lang, "choose_category"), reply_markup={"inline_keyboard": rows})


# ------------------------------------------------------------------- anime --
@router.callback_query(F.data.startswith("anime:"))
async def anime_details(callback: CallbackQuery, db_session, db_user: User):
    lang = lang_of(db_user)
    _, anime_id, page = callback.data.split(":")
    anime = (await db_session.execute(
        select(Anime).where(Anime.id == int(anime_id))
        .options(selectinload(Anime.genres), selectinload(Anime.episodes))
    )).scalars().unique().first()
    if anime is None:
        await callback.answer(t(lang, "anime_not_found"), show_alert=True)
        return

    fav = (await db_session.execute(
        select(Favorite).where(Favorite.user_id == db_user.id, Favorite.anime_id == anime.id)
    )).scalar_one_or_none() is not None

    db_session.add(AnimeView(user_id=db_user.id, anime_id=anime.id))
    anime.views_count = (anime.views_count or 0) + 1
    await db_session.commit()

    genres = ", ".join(g.name for g in anime.genres) or "—"
    episodes = len([e for e in anime.episodes if e.is_published])
    dubbing = ", ".join(dubbing_label(c) for c in (anime.dubbing_languages or [])) or "—"
    caption = (
        f"<b>{_escape(anime.title)}</b>\n"
        f"<i>{_escape(anime.alt_title)}</i>\n\n"
        f"{_escape(anime.description)[:700]}\n\n"
        f"⭐ <b>{t(lang, 'lbl_rating')}:</b> {anime.rating:.1f}/10\n"
        f"📅 <b>{t(lang, 'lbl_year')}:</b> {anime.year}\n"
        f"🎭 <b>{t(lang, 'lbl_genres')}:</b> {genres}\n"
        f"📺 <b>{t(lang, 'lbl_episodes')}:</b> {episodes or anime.episodes_total}\n"
        f"🟢 <b>{t(lang, 'lbl_status')}:</b> {status_label(lang, anime.status)}\n"
        f"🗣 <b>{t(lang, 'lbl_dubbing')}:</b> {dubbing}"
    )
    published_episodes = len([e for e in anime.episodes if e.is_published])
    markup = keyboards.anime_keyboard(
        anime.id, fav, int(page), anime.slug,
        t(lang, "watch_share", title=anime.title, app=settings.app_name),
        episodes_count=published_episodes or anime.episodes_total, lang=lang,
    )
    await callback.answer()
    if anime.poster_url:
        await callback.message.answer_photo(anime.poster_url, caption=caption, reply_markup=markup)
    else:
        await callback.message.answer(caption, reply_markup=markup)


@router.callback_query(F.data.startswith("fav:"))
async def toggle_favorite(callback: CallbackQuery, db_session, db_user: User):
    lang = lang_of(db_user)
    _, anime_id_raw, page = callback.data.split(":")
    anime_id = int(anime_id_raw)
    existing = (await db_session.execute(
        select(Favorite).where(Favorite.user_id == db_user.id, Favorite.anime_id == anime_id)
    )).scalar_one_or_none()
    if existing:
        await db_session.delete(existing)
        await db_session.commit()
        await callback.answer(t(lang, "fav_removed"))
        added = False
    else:
        anime = await db_session.get(Anime, anime_id)
        if anime is None:
            await callback.answer(t(lang, "anime_not_found"), show_alert=True)
            return
        db_session.add(Favorite(user_id=db_user.id, anime_id=anime_id))
        await db_session.commit()
        await callback.answer(t(lang, "fav_added"))
        added = True
    anime = await db_session.get(Anime, anime_id)
    if anime and callback.message.reply_markup:
        try:
            episodes = (await db_session.execute(
                select(func.count(Episode.id)).where(Episode.anime_id == anime_id, Episode.is_published.is_(True))
            )).scalar_one()
            await callback.message.edit_reply_markup(
                reply_markup=keyboards.anime_keyboard(
                    anime_id, added, int(page), anime.slug, anime.title,
                    episodes_count=episodes or anime.episodes_total, lang=lang,
                )
            )
        except Exception:
            pass


# --------------------------------------------------------------- favorites --
@router.callback_query(F.data.startswith("favs:"))
@router.message(Command("favorites"))
async def show_favorites(event: Message | CallbackQuery, db_session, db_user: User):
    lang = lang_of(db_user)
    page = int(event.data.split(":")[1]) if isinstance(event, CallbackQuery) else 0
    rows = await db_session.execute(
        select(Favorite).where(Favorite.user_id == db_user.id).order_by(Favorite.created_at.desc())
    )
    favorites = list(rows.scalars())
    items = [f.anime for f in favorites if f.anime is not None]
    pages = max((len(items) + PAGE_SIZE - 1) // PAGE_SIZE, 1)
    page = max(0, min(page, pages - 1))
    text, markup = _list_view(items[page * PAGE_SIZE:(page + 1) * PAGE_SIZE], page, pages,
                              "favs", t(lang, "favs_title", count=len(items)), lang)
    if isinstance(event, CallbackQuery):
        await event.answer()
        await event.message.edit_text(text, reply_markup=markup)
    else:
        await event.answer(text, reply_markup=markup)


@router.callback_query(F.data == "recent")
async def recently_viewed(callback: CallbackQuery, db_session, db_user: User):
    lang = lang_of(db_user)
    rows = await db_session.execute(
        select(AnimeView).where(AnimeView.user_id == db_user.id)
        .order_by(AnimeView.viewed_at.desc()).limit(30)
    )
    seen, items = set(), []
    for view in rows.scalars():
        if view.anime_id in seen or view.anime is None:
            continue
        seen.add(view.anime_id)
        items.append(view.anime)
    text = t(lang, "recent_title") + "\n\n" + (
        "\n\n".join(_anime_line(a, lang) for a in items[:10]) if items else t(lang, "recent_empty")
    )
    buttons = [[{"text": f"📺 {a.title[:40]}", "callback_data": f"anime:{a.id}:0"}] for a in items[:10]]
    rows_kb = buttons + [[{"text": t(lang, "btn_main_menu"), "callback_data": "menu"}]]
    await callback.answer()
    await callback.message.edit_text(text, reply_markup={"inline_keyboard": rows_kb})


# ----------------------------------------------------------------- profile --
@router.callback_query(F.data == "profile")
@router.message(Command("profile"))
async def profile(event: Message | CallbackQuery, db_session, db_user: User):
    lang = lang_of(db_user)
    favorites = (await db_session.execute(
        select(func.count(Favorite.id)).where(Favorite.user_id == db_user.id))).scalar_one()
    views = (await db_session.execute(
        select(func.count(AnimeView.id)).where(AnimeView.user_id == db_user.id))).scalar_one()
    refs = (await db_session.execute(
        select(func.count(User.id)).where(User.referred_by_id == db_user.id))).scalar_one()
    rank = (await db_session.execute(
        select(func.count(User.id)).where(User.points > db_user.points))).scalar_one() + 1
    text = (
        f"👤 <b>{_escape(db_user.first_name)}</b>"
        + (f" (@{db_user.username})" if db_user.username else "") + "\n\n"
        f"🆔 Telegram ID: <code>{db_user.telegram_id}</code>\n"
        f"{t(lang, 'profile_points')} <b>{db_user.points}</b>\n"
        f"{t(lang, 'profile_rank')} <b>#{rank}</b>\n"
        f"{t(lang, 'profile_favorites')} <b>{favorites}</b>\n"
        f"{t(lang, 'profile_viewed')} <b>{views}</b>\n"
        f"{t(lang, 'profile_invited')} <b>{refs}</b>\n"
        f"🌐 <b>{t(lang, 'btn_language')}:</b> {db_user.language or 'uz'}\n"
        f"{t(lang, 'profile_joined')} {db_user.created_at.strftime('%d %b %Y')}"
    )
    rows = [
        [{"text": t(lang, "btn_favorites"), "callback_data": "favs:0"},
         {"text": t(lang, "btn_referral"), "callback_data": "referral"}],
        [{"text": t(lang, "btn_language"), "callback_data": "lang"}],
    ]
    if keyboards.has_public_miniapp():
        rows.append([{"text": t(lang, "btn_open_app_short"), "url": keyboards.miniapp_url()}])
    rows.append([{"text": t(lang, "btn_main_menu"), "callback_data": "menu"}])
    markup = {"inline_keyboard": rows}
    if isinstance(event, CallbackQuery):
        await event.answer()
        await event.message.edit_text(text, reply_markup=markup)
    else:
        await event.answer(text, reply_markup=markup)


# ---------------------------------------------------------------- referral --
@router.callback_query(F.data == "referral")
@router.message(Command("referral"))
async def referral(event: Message | CallbackQuery, db_session, db_user: User):
    lang = lang_of(db_user)
    cfg = await get_setting(db_session, "referral")
    points = int(cfg.get("points", 25))
    link = f"https://t.me/{settings.bot_username}?start=ref_{db_user.referral_code}"
    refs = await referral_service.referrals_of(db_session, db_user.id)
    text = (
        t(lang, "ref_title") + "\n\n"
        + t(lang, "ref_body", points=points) + "\n\n"
        + f"🔗 <code>{link}</code>\n\n"
        + f"{t(lang, 'ref_invited')} <b>{len(refs)}</b>\n"
        + f"{t(lang, 'ref_points')} <b>{db_user.points}</b>"
    )
    share_text = t(lang, "ref_share_text", app=settings.app_name)
    share = f"https://t.me/share/url?url={link}&text={share_text.replace(' ', '%20')}"
    markup = {"inline_keyboard": [
        [{"text": t(lang, "btn_share_invite"), "url": share}],
        [{"text": t(lang, "btn_main_menu"), "callback_data": "menu"}],
    ]}
    if isinstance(event, CallbackQuery):
        await event.answer()
        await event.message.edit_text(text, reply_markup=markup)
    else:
        await event.answer(text, reply_markup=markup)


# ----------------------------------------------------------- notifications --
@router.callback_query(F.data == "notifications")
async def notifications(callback: CallbackQuery, db_session, db_user: User):
    lang = lang_of(db_user)
    rows = await db_session.execute(
        select(Notification)
        .where((Notification.user_id == db_user.id) | (Notification.user_id.is_(None)))
        .order_by(Notification.created_at.desc()).limit(10)
    )
    notes = list(rows.scalars())
    if not notes:
        text = t(lang, "notif_title") + "\n\n" + t(lang, "notif_empty")
    else:
        blocks = []
        for note in notes:
            blocks.append(f"{'🔴' if not note.is_read else '⚪️'} <b>{_escape(note.title)}</b>\n{_escape(note.body)[:200]}")
        text = t(lang, "notif_title") + "\n\n" + "\n\n".join(blocks)
    await callback.answer()
    await callback.message.edit_text(text, reply_markup=keyboards.back_menu(lang))


# ------------------------------------------------------------ subscription --
@router.callback_query(F.data == "check_sub")
async def check_subscription(callback: CallbackQuery, db_session, db_user: User):
    lang = lang_of(db_user)
    enabled, subscribed, channels = await subscription_service.check_user(db_session, db_user.telegram_id)
    if not enabled or subscribed:
        db_user.is_verified = True
        await db_session.commit()
        await callback.answer(t(lang, "verified"))
        await callback.message.edit_text(t(lang, "sub_confirmed"),
                                         reply_markup=keyboards.main_menu(lang))
        return
    await callback.answer(t(lang, "sub_still"), show_alert=True)
    await callback.message.edit_reply_markup(reply_markup=keyboards.subscribe_keyboard(channels, lang))


@router.message(F.text.startswith("/"))
async def unknown_command(message: Message, db_user: User):
    lang = lang_of(db_user)
    await message.answer(t(lang, "unknown_command"), reply_markup=keyboards.back_menu(lang))


@router.callback_query(F.data == "help")
async def callback_help(callback: CallbackQuery, db_user: User):
    lang = lang_of(db_user)
    await callback.answer()
    await callback.message.edit_text(t(lang, "help_short"), reply_markup=keyboards.back_menu(lang))

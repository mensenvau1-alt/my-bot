"""Admin dashboard API: stats, catalog CRUD, channels, users, broadcast, settings, logs."""
from __future__ import annotations

import asyncio
import re
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_admin, superadmin_only
from app.api.serializers import anime_card, anime_detail
from app.core.config import settings
from app.core.security import create_token, hash_password, validate_init_data, verify_password
from app.db.session import SessionLocal, get_db
from app.i18n import DUBBING_LANGUAGES
from app.models import (
    AdminUser,
    Anime,
    AnimeView,
    AuditLog,
    Broadcast,
    Channel,
    ChannelPost,
    Episode,
    Favorite,
    Genre,
    Notification,
    User,
)
from app.schemas import (
    AdminAnimeOut,
    AdminLoginIn,
    AdminMeOut,
    AdminUserOut,
    AnimeIn,
    BroadcastIn,
    BroadcastOut,
    ChannelIn,
    ChannelOut,
    ChannelPostOut,
    DashboardStats,
    EpisodeIn,
    EpisodeOut,
    GenreIn,
    GenreOut,
    LogOut,
    ScheduleIn,
    SettingsIn,
    SettingsOut,
)
from app.services import posting, telegram
from app.services.logging import write_log
from app.services.settings import get_setting, set_setting

public_router = APIRouter(prefix="/api/admin/auth", tags=["admin-auth"])
router = APIRouter(prefix="/api/admin", tags=["admin"])


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:150] or uuid.uuid4().hex[:8]


# ------------------------------------------------------------------ auth ----
async def _unique_admin_email(db: AsyncSession, telegram_id: int) -> str:
    base = f"tg{telegram_id}@telegram.local"
    candidate = base
    idx = 1
    while (await db.execute(select(AdminUser.id).where(AdminUser.email == candidate))).scalar_one_or_none():
        idx += 1
        candidate = f"tg{telegram_id}-{idx}@telegram.local"
    return candidate


@public_router.post("/login", response_model=AdminMeOut)
async def admin_login(payload: AdminLoginIn, db: AsyncSession = Depends(get_db)):
    admin = (await db.execute(select(AdminUser).where(AdminUser.email == payload.email.lower()))).scalar_one_or_none()
    if admin is None or not verify_password(payload.password, admin.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")
    if not admin.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This admin account is disabled")
    admin.last_login_at = datetime.now(UTC)
    await db.commit()
    return AdminMeOut(admin=admin, access_token=create_token(str(admin.id), "admin"))


@public_router.post("/telegram", response_model=AdminMeOut)
async def admin_login_telegram(body: dict, db: AsyncSession = Depends(get_db)):
    init_data = str(body.get("init_data", ""))
    if not init_data:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "init_data is required")
    data = validate_init_data(init_data)
    tg_id = int(data["user"]["id"])
    is_super = tg_id in settings.superadmins
    email = await _unique_admin_email(db, tg_id)
    admin = (await db.execute(select(AdminUser).where(AdminUser.email == email))).scalar_one_or_none()
    if admin is None:
        if not is_super:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "This Telegram account is not an administrator")
        admin = AdminUser(
            email=email,
            password_hash=hash_password(uuid.uuid4().hex),
            name=data["user"].get("first_name", "Telegram admin"),
            role="superadmin",
        )
        db.add(admin)
        await db.commit()
        await db.refresh(admin)
    if not admin.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This admin account is disabled")
    admin.last_login_at = datetime.now(UTC)
    await db.commit()
    return AdminMeOut(admin=admin, access_token=create_token(str(admin.id), "admin"))


@router.get("/auth/me", response_model=AdminMeOut)
async def admin_me(admin: AdminUser = Depends(get_current_admin)):
    return AdminMeOut(admin=admin)


# ----------------------------------------------------------------- stats ----
@router.get("/stats", response_model=DashboardStats)
async def dashboard_stats(db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin)):
    now = datetime.now(UTC)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = today - timedelta(days=7)
    active_since = now - timedelta(days=7)

    async def count(query) -> int:
        return (await db.execute(query)).scalar_one()

    total_users = await count(select(func.count(User.id)))
    active_users = await count(select(func.count(User.id)).where(User.last_active_at >= active_since))
    new_today = await count(select(func.count(User.id)).where(User.created_at >= today))
    banned = await count(select(func.count(User.id)).where(User.is_banned.is_(True)))
    total_anime = await count(select(func.count(Anime.id)))
    total_episodes = await count(select(func.count(Episode.id)))
    total_favorites = await count(select(func.count(Favorite.id)))
    total_views = await count(select(func.count(AnimeView.id)))
    total_channels = await count(select(func.count(Channel.id)))
    scheduled = await count(select(func.count(ChannelPost.id)).where(ChannelPost.status.in_(["scheduled", "queued"])))
    sent = await count(select(func.count(ChannelPost.id)).where(ChannelPost.status == "sent"))

    top_rows = await db.execute(
        select(Anime.id, Anime.title, Anime.views_count, Anime.rating)
        .order_by(Anime.views_count.desc()).limit(5)
    )
    top_anime = [{"id": r[0], "title": r[1], "views": r[2], "rating": r[3]} for r in top_rows.all()]

    signups = []
    for offset in range(6, -1, -1):
        day_start = today - timedelta(days=offset)
        day_end = day_start + timedelta(days=1)
        n = await count(select(func.count(User.id)).where(User.created_at >= day_start, User.created_at < day_end))
        signups.append({"date": day_start.strftime("%Y-%m-%d"), "count": n})

    recent_rows = await db.execute(select(User).order_by(User.created_at.desc()).limit(6))
    recent_users = [
        {"id": u.id, "name": u.first_name, "username": u.username, "created_at": u.created_at.isoformat()}
        for u in recent_rows.scalars()
    ]

    return DashboardStats(
        total_users=total_users, active_users=active_users, new_users_today=new_today, banned_users=banned,
        total_anime=total_anime, total_episodes=total_episodes, total_favorites=total_favorites,
        total_views=total_views, total_channels=total_channels, scheduled_posts=scheduled, sent_posts=sent,
        top_anime=top_anime, signups_7d=signups, recent_users=recent_users,
    )


# ----------------------------------------------------------------- anime ----
async def _apply_anime_payload(db: AsyncSession, anime: Anime, payload: AnimeIn) -> Anime:
    slug = payload.slug or _slugify(payload.title)
    clash = (await db.execute(
        select(Anime.id).where(Anime.slug == slug, Anime.id != (anime.id or 0))
    )).scalar_one_or_none()
    if clash:
        slug = f"{slug}-{uuid.uuid4().hex[:4]}"
    anime.slug = slug
    anime.title = payload.title
    anime.alt_title = payload.alt_title
    anime.description = payload.description
    anime.poster_url = payload.poster_url
    anime.cover_url = payload.cover_url
    anime.year = payload.year
    anime.rating = payload.rating
    anime.episodes_total = payload.episodes_total
    anime.status = payload.status
    anime.language = payload.language
    anime.dubbing_languages = [code for code in (payload.dubbing_languages or []) if code in DUBBING_LANGUAGES]
    anime.subtitle_languages = payload.subtitle_languages
    anime.age_rating = payload.age_rating
    anime.studio = payload.studio
    anime.legal_source_url = payload.legal_source_url
    anime.is_published = payload.is_published
    if payload.genre_ids:
        rows = await db.execute(select(Genre).where(Genre.id.in_(payload.genre_ids)))
        anime.genres = list(rows.scalars())
    elif anime.id is None:
        anime.genres = []
    return anime


@router.get("/anime")
async def admin_list_anime(
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
    q: str | None = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
):
    query = select(Anime).options(selectinload(Anime.genres), selectinload(Anime.episodes))
    count_q = select(func.count(Anime.id))
    if q:
        cond = or_(Anime.title.ilike(f"%{q}%"), Anime.alt_title.ilike(f"%{q}%"))
        query = query.where(cond)
        count_q = count_q.where(cond)
    total = (await db.execute(count_q)).scalar_one()
    rows = await db.execute(query.order_by(Anime.created_at.desc()).offset((page - 1) * limit).limit(limit))
    return {
        "items": [anime_card(a).model_dump() for a in rows.scalars().unique()],
        "total": total, "page": page, "limit": limit,
    }


@router.post("/anime", response_model=AdminAnimeOut, status_code=201)
async def create_anime(payload: AnimeIn, db: AsyncSession = Depends(get_db),
                       admin: AdminUser = Depends(get_current_admin)):
    anime = await _apply_anime_payload(db, Anime(title=payload.title), payload)
    db.add(anime)
    await db.commit()
    await db.refresh(anime, ["genres", "episodes"])

    if anime.is_published:
        db.add(Notification(
            user_id=None, kind="anime", title=f"New anime: {anime.title}",
            body=(anime.description or "")[:280], anime_id=anime.id,
        ))
        await db.commit()

    if payload.auto_post:
        channels = (await db.execute(select(Channel.id).where(Channel.auto_post.is_(True), Channel.is_active.is_(True)))).scalars().all()
        await posting.schedule_anime(db, anime, list(channels))
    await write_log(db, "info", "admin", f"{admin.email} created anime {anime.title}")
    await db.refresh(anime, ["genres", "episodes"])
    return anime_detail(anime)


@router.get("/anime/{anime_id}", response_model=AdminAnimeOut)
async def admin_get_anime(anime_id: int, db: AsyncSession = Depends(get_db),
                          admin: AdminUser = Depends(get_current_admin)):
    anime = (await db.execute(
        select(Anime).where(Anime.id == anime_id)
        .options(selectinload(Anime.genres), selectinload(Anime.episodes))
    )).scalars().unique().first()
    if anime is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Anime not found")
    return anime_detail(anime)


@router.put("/anime/{anime_id}", response_model=AdminAnimeOut)
async def update_anime(anime_id: int, payload: AnimeIn, db: AsyncSession = Depends(get_db),
                       admin: AdminUser = Depends(get_current_admin)):
    anime = (await db.execute(
        select(Anime).where(Anime.id == anime_id)
        .options(selectinload(Anime.genres), selectinload(Anime.episodes))
    )).scalars().unique().first()
    if anime is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Anime not found")
    await _apply_anime_payload(db, anime, payload)
    await db.commit()
    await db.refresh(anime, ["genres", "episodes"])
    await write_log(db, "info", "admin", f"{admin.email} updated anime {anime.title}")
    return anime_detail(anime)


@router.delete("/anime/{anime_id}")
async def delete_anime(anime_id: int, db: AsyncSession = Depends(get_db),
                       admin: AdminUser = Depends(get_current_admin)):
    anime = await db.get(Anime, anime_id)
    if anime is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Anime not found")
    await db.delete(anime)
    await db.commit()
    await write_log(db, "warn", "admin", f"{admin.email} deleted anime #{anime_id}")
    return {"ok": True}


@router.post("/anime/{anime_id}/publish", response_model=list[ChannelPostOut])
async def publish_anime(anime_id: int, payload: dict, background: BackgroundTasks,
                        db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin)):
    anime = await db.get(Anime, anime_id)
    if anime is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Anime not found")
    channel_ids = [int(x) for x in payload.get("channel_ids", [])]
    when_raw = payload.get("scheduled_at")
    when = datetime.fromisoformat(when_raw.replace("Z", "+00:00")) if when_raw else None
    posts = await posting.schedule_anime(db, anime, channel_ids, when)
    if not when:
        background.add_task(_publish_now, [p.id for p in posts])
    await write_log(db, "info", "admin", f"{admin.email} queued {len(posts)} posts for {anime.title}")
    return posts


async def _publish_now(post_ids: list[int]) -> None:
    async with SessionLocal() as session:
        for pid in post_ids:
            post = await session.get(ChannelPost, pid)
            if post is not None:
                post.status = "sending"
                await session.commit()
                await posting.publish_post(session, post)


# -------------------------------------------------------------- episodes ----
@router.get("/anime/{anime_id}/episodes", response_model=list[EpisodeOut])
async def admin_episodes(anime_id: int, db: AsyncSession = Depends(get_db),
                         admin: AdminUser = Depends(get_current_admin)):
    rows = await db.execute(select(Episode).where(Episode.anime_id == anime_id).order_by(Episode.number))
    return [EpisodeOut.model_validate(e) for e in rows.scalars()]


@router.post("/anime/{anime_id}/episodes", response_model=EpisodeOut, status_code=201)
async def create_episode(anime_id: int, payload: EpisodeIn, background: BackgroundTasks,
                         db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin)):
    anime = await db.get(Anime, anime_id)
    if anime is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Anime not found")
    exists = (await db.execute(
        select(Episode.id).where(Episode.anime_id == anime_id, Episode.number == payload.number)
    )).scalar_one_or_none()
    if exists:
        raise HTTPException(status.HTTP_409_CONFLICT, "Episode number already exists")
    episode = Episode(
        anime_id=anime_id,
        number=payload.number,
        title=payload.title,
        description=payload.description,
        thumbnail_url=payload.thumbnail_url,
        video_url=payload.video_url,
        duration=payload.duration,
        air_date=payload.air_date,
        is_published=payload.is_published,
    )
    db.add(episode)
    if payload.number > anime.episodes_total:
        anime.episodes_total = payload.number
    await db.commit()
    await db.refresh(episode)
    if payload.announce and episode.is_published:
        db.add(Notification(
            user_id=None, kind="episode", title=f"New episode: {anime.title}",
            body=f"Episode {episode.number} is out now.", anime_id=anime.id,
        ))
        await db.commit()
        background.add_task(_announce_episode, anime.id, episode.id)
    await write_log(db, "info", "admin", f"{admin.email} added episode {payload.number} to {anime.title}")
    return episode


async def _announce_episode(anime_id: int, episode_id: int) -> None:
    async with SessionLocal() as session:
        anime = await session.get(Anime, anime_id)
        episode = await session.get(Episode, episode_id)
        if anime and episode:
            await posting.announce_episode(session, anime, episode)


@router.put("/episodes/{episode_id}", response_model=EpisodeOut)
async def update_episode(episode_id: int, payload: EpisodeIn, db: AsyncSession = Depends(get_db),
                         admin: AdminUser = Depends(get_current_admin)):
    episode = await db.get(Episode, episode_id)
    if episode is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Episode not found")
    for field in ("number", "title", "description", "thumbnail_url", "video_url", "duration",
                  "air_date", "is_published"):
        setattr(episode, field, getattr(payload, field))
    await db.commit()
    await db.refresh(episode)
    return episode


@router.delete("/episodes/{episode_id}")
async def delete_episode(episode_id: int, db: AsyncSession = Depends(get_db),
                         admin: AdminUser = Depends(get_current_admin)):
    episode = await db.get(Episode, episode_id)
    if episode is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Episode not found")
    await db.delete(episode)
    await db.commit()
    return {"ok": True}


@router.post("/episodes/{episode_id}/announce")
async def announce_episode(episode_id: int, background: BackgroundTasks,
                           db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin)):
    episode = await db.get(Episode, episode_id)
    if episode is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Episode not found")
    background.add_task(_announce_episode, episode.anime_id, episode.id)
    return {"ok": True}


# ---------------------------------------------------------------- genres ----
@router.get("/genres", response_model=list[GenreOut])
async def admin_genres(db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin)):
    return list((await db.execute(select(Genre).order_by(Genre.name))).scalars())


@router.post("/genres", response_model=GenreOut, status_code=201)
async def create_genre(payload: GenreIn, db: AsyncSession = Depends(get_db),
                       admin: AdminUser = Depends(get_current_admin)):
    slug = payload.slug or _slugify(payload.name)
    if (await db.execute(select(Genre.id).where(Genre.slug == slug))).scalar_one_or_none():
        raise HTTPException(status.HTTP_409_CONFLICT, "Genre already exists")
    genre = Genre(name=payload.name, slug=slug, emoji=payload.emoji)
    db.add(genre)
    await db.commit()
    await db.refresh(genre)
    return genre


@router.put("/genres/{genre_id}", response_model=GenreOut)
async def update_genre(genre_id: int, payload: GenreIn, db: AsyncSession = Depends(get_db),
                       admin: AdminUser = Depends(get_current_admin)):
    genre = await db.get(Genre, genre_id)
    if genre is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Genre not found")
    genre.name = payload.name
    genre.slug = payload.slug or _slugify(payload.name)
    genre.emoji = payload.emoji
    await db.commit()
    await db.refresh(genre)
    return genre


@router.delete("/genres/{genre_id}")
async def delete_genre(genre_id: int, db: AsyncSession = Depends(get_db),
                       admin: AdminUser = Depends(get_current_admin)):
    genre = await db.get(Genre, genre_id)
    if genre is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Genre not found")
    await db.delete(genre)
    await db.commit()
    return {"ok": True}


# --------------------------------------------------------------- uploads ----
ALLOWED_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}


@router.post("/upload")
async def upload_image(file: UploadFile = File(...), admin: AdminUser = Depends(get_current_admin)):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only JPEG, PNG, WEBP or GIF images are allowed")
    data = await file.read()
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            f"Image is larger than {settings.max_upload_mb} MB")
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Empty file")

    folder = Path(settings.upload_dir) / "posters"
    await asyncio.to_thread(folder.mkdir, parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}{ALLOWED_TYPES[file.content_type]}"
    target = folder / name
    await asyncio.to_thread(target.write_bytes, data)
    return {"url": f"{settings.backend_url}/uploads/posters/{name}"}


# -------------------------------------------------------------- channels ----
@router.get("/channels", response_model=list[ChannelOut])
async def list_channels(db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin)):
    return list((await db.execute(select(Channel).order_by(Channel.created_at.desc()))).scalars())


@router.post("/channels", response_model=ChannelOut, status_code=201)
async def create_channel(payload: ChannelIn, db: AsyncSession = Depends(get_db),
                        admin: AdminUser = Depends(get_current_admin)):
    if (await db.execute(select(Channel.id).where(Channel.chat_id == payload.chat_id))).scalar_one_or_none():
        raise HTTPException(status.HTTP_409_CONFLICT, "Channel already connected")
    invite = payload.invite_link or (f"https://t.me/{payload.username}" if payload.username else "")
    if not invite:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Give a channel username or invite link")
    channel = Channel(
        chat_id=payload.chat_id, title=payload.title, username=payload.username,
        invite_link=invite, require_subscription=payload.require_subscription,
        auto_post=payload.auto_post, is_active=payload.is_active,
    )
    db.add(channel)
    await db.commit()
    await db.refresh(channel)
    await write_log(db, "info", "admin", f"{admin.email} connected channel {payload.title}")
    return channel


@router.put("/channels/{channel_id}", response_model=ChannelOut)
async def update_channel(channel_id: int, payload: ChannelIn, db: AsyncSession = Depends(get_db),
                        admin: AdminUser = Depends(get_current_admin)):
    channel = await db.get(Channel, channel_id)
    if channel is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Channel not found")
    channel.chat_id = payload.chat_id
    channel.title = payload.title
    channel.username = payload.username
    channel.invite_link = payload.invite_link or channel.invite_link
    channel.require_subscription = payload.require_subscription
    channel.auto_post = payload.auto_post
    channel.is_active = payload.is_active
    await db.commit()
    await db.refresh(channel)
    return channel


@router.delete("/channels/{channel_id}")
async def delete_channel(channel_id: int, db: AsyncSession = Depends(get_db),
                        admin: AdminUser = Depends(get_current_admin)):
    channel = await db.get(Channel, channel_id)
    if channel is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Channel not found")
    await db.delete(channel)
    await db.commit()
    return {"ok": True}


@router.post("/channels/{channel_id}/verify")
async def verify_channel(channel_id: int, db: AsyncSession = Depends(get_db),
                        admin: AdminUser = Depends(get_current_admin)):
    channel = await db.get(Channel, channel_id)
    if channel is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Channel not found")
    if not telegram.is_configured():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "BOT_TOKEN is not configured")
    try:
        info = await telegram.get_chat(channel.chat_id)
        me = await telegram.call("getMe")
        member = await telegram.get_chat_member(channel.chat_id, me["id"])
    except telegram.TelegramError as exc:
        await write_log(db, "error", "channel", f"Channel verify failed: {exc}")
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    is_admin = member.get("status") in {"administrator", "creator"}
    channel.title = info.get("title", channel.title)
    channel.username = info.get("username", channel.username)
    await db.commit()
    return {"ok": is_admin, "bot_is_admin": is_admin,
            "message": "Bot is an admin" if is_admin else "Add the bot as a channel administrator"}


# ------------------------------------------------------------------ posts ----
@router.get("/posts", response_model=list[ChannelPostOut])
async def list_posts(db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin),
                     status_filter: str | None = Query(default=None, alias="status"),
                     limit: int = Query(default=50, ge=1, le=200)):
    query = select(ChannelPost).order_by(ChannelPost.created_at.desc()).limit(limit)
    if status_filter:
        query = query.where(ChannelPost.status == status_filter)
    return list((await db.execute(query)).scalars())


@router.post("/posts/schedule", response_model=list[ChannelPostOut])
async def schedule_post(payload: ScheduleIn, db: AsyncSession = Depends(get_db),
                        admin: AdminUser = Depends(get_current_admin)):
    anime = await db.get(Anime, payload.anime_id)
    if anime is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Anime not found")
    posts = await posting.schedule_anime(db, anime, payload.channel_ids, payload.scheduled_at)
    return posts


@router.post("/posts/{post_id}/reschedule", response_model=ChannelPostOut)
async def reschedule_post(post_id: int, body: dict, db: AsyncSession = Depends(get_db),
                          admin: AdminUser = Depends(get_current_admin)):
    post = await db.get(ChannelPost, post_id)
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    raw = body.get("scheduled_at")
    if not raw:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "scheduled_at is required")
    post.scheduled_at = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    post.status = "scheduled"
    post.error = None
    await db.commit()
    await db.refresh(post)
    return post


@router.post("/posts/{post_id}/publish", response_model=ChannelPostOut)
async def publish_post_now(post_id: int, background: BackgroundTasks, db: AsyncSession = Depends(get_db),
                           admin: AdminUser = Depends(get_current_admin)):
    post = await db.get(ChannelPost, post_id)
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    post.status = "sending"
    await db.commit()
    background.add_task(_publish_now, [post.id])
    await db.refresh(post)
    return post


@router.delete("/posts/{post_id}")
async def delete_post(post_id: int, db: AsyncSession = Depends(get_db),
                      admin: AdminUser = Depends(get_current_admin)):
    post = await db.get(ChannelPost, post_id)
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    if post.status == "sent" and post.message_id:
        channel = await db.get(Channel, post.channel_id)
        if channel is not None:
            await telegram.delete_message(channel.chat_id, post.message_id)
    await db.delete(post)
    await db.commit()
    return {"ok": True}


# ------------------------------------------------------------------ users ----
@router.get("/users")
async def list_users(db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin),
                     q: str | None = None, banned: bool | None = None,
                     page: int = Query(default=1, ge=1), limit: int = Query(default=25, ge=1, le=100)):
    query = select(User)
    count_q = select(func.count(User.id))
    if q:
        value = q.lstrip("@")
        cond = or_(User.username.ilike(f"%{value}%"), User.first_name.ilike(f"%{value}%"),
                   User.telegram_id == (int(value) if value.isdigit() else -1))
        query = query.where(cond)
        count_q = count_q.where(cond)
    if banned is not None:
        query = query.where(User.is_banned.is_(banned))
        count_q = count_q.where(User.is_banned.is_(banned))
    total = (await db.execute(count_q)).scalar_one()
    rows = await db.execute(query.order_by(User.created_at.desc()).offset((page - 1) * limit).limit(limit))
    items = []
    for u in rows.scalars():
        views = (await db.execute(select(func.count(AnimeView.id)).where(AnimeView.user_id == u.id))).scalar_one()
        items.append(AdminUserOut(**u.__dict__, views=views))
    return {"items": items, "total": total, "page": page, "limit": limit}


@router.post("/users/{user_id}/ban")
async def ban_user(user_id: int, body: dict | None = None, db: AsyncSession = Depends(get_db),
                   admin: AdminUser = Depends(get_current_admin)):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    user.is_banned = True
    user.ban_reason = (body or {}).get("reason") or "Violated the platform rules"
    await db.commit()
    await write_log(db, "warn", "admin", f"{admin.email} banned user {user.telegram_id}")
    return {"ok": True}


@router.post("/users/{user_id}/unban")
async def unban_user(user_id: int, db: AsyncSession = Depends(get_db),
                     admin: AdminUser = Depends(get_current_admin)):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    user.is_banned = False
    user.ban_reason = None
    await db.commit()
    await write_log(db, "info", "admin", f"{admin.email} unbanned user {user.telegram_id}")
    return {"ok": True}


# -------------------------------------------------------------- broadcast ----
@router.get("/broadcasts", response_model=list[BroadcastOut])
async def list_broadcasts(db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin)):
    return list((await db.execute(select(Broadcast).order_by(Broadcast.created_at.desc()).limit(50))).scalars())


@router.post("/broadcasts", response_model=BroadcastOut, status_code=201)
async def send_broadcast(payload: BroadcastIn, background: BackgroundTasks, db: AsyncSession = Depends(get_db),
                         admin: AdminUser = Depends(get_current_admin)):
    broadcast = Broadcast(text=payload.text, image_url=payload.image_url, status="pending", created_by=admin.email)
    db.add(broadcast)
    db.add(Notification(user_id=None, kind="system", title="Announcement", body=payload.text))
    await db.commit()
    await db.refresh(broadcast)
    background.add_task(_run_broadcast, broadcast.id, payload.only_active)
    return broadcast


async def _run_broadcast(broadcast_id: int, only_active: bool) -> None:
    async with SessionLocal() as session:
        broadcast = await session.get(Broadcast, broadcast_id)
        if broadcast is None:
            return
        query = select(User).where(User.is_banned.is_(False))
        if only_active:
            query = query.where(User.last_active_at >= datetime.now(UTC) - timedelta(days=30))
        users = list((await session.execute(query)).scalars())
        sent = failed = 0
        broadcast.status = "sending"
        await session.commit()
        for user in users:
            try:
                if broadcast.image_url:
                    await telegram.send_photo(user.telegram_id, broadcast.image_url, broadcast.text)
                else:
                    await telegram.send_message(user.telegram_id, broadcast.text)
                sent += 1
            except Exception:  # noqa: BLE001 - blocked users and network errors are counted
                failed += 1
            if sent % 20 == 0:
                broadcast.sent_count = sent
                broadcast.failed_count = failed
                await session.commit()
            await asyncio.sleep(0.05)
        broadcast.sent_count = sent
        broadcast.failed_count = failed
        broadcast.status = "sent" if telegram.is_configured() else "failed"
        if not telegram.is_configured():
            broadcast.status = "skipped"
            broadcast.failed_count = len(users)
        await session.commit()


# --------------------------------------------------------------- settings ----
@router.get("/settings", response_model=SettingsOut)
async def read_settings(db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin)):
    mandatory = await get_setting(db, "mandatory_subscription")
    referral = await get_setting(db, "referral")
    notifications = await get_setting(db, "notifications")
    bot = await get_setting(db, "bot")
    return SettingsOut(
        mandatory_subscription=bool(mandatory.get("enabled")),
        referral_points=int(referral.get("points", 25)),
        referral_welcome_text=referral.get("welcome_text", ""),
        notifications_enabled=bool(notifications.get("enabled", True)),
        maintenance_mode=bool(bot.get("maintenance_mode", False)),
        bot_welcome_text=bot.get("welcome_text", ""),
        bot_username=settings.bot_username,
        bot_configured=telegram.is_configured(),
    )


@router.put("/settings", response_model=SettingsOut)
async def update_settings(payload: SettingsIn, db: AsyncSession = Depends(get_db),
                          admin: AdminUser = Depends(superadmin_only)):
    await set_setting(db, "mandatory_subscription", {"enabled": payload.mandatory_subscription})
    await set_setting(db, "referral", {"points": payload.referral_points,
                                       "welcome_text": payload.referral_welcome_text})
    await set_setting(db, "notifications", {"enabled": payload.notifications_enabled})
    await set_setting(db, "bot", {"maintenance_mode": payload.maintenance_mode,
                                  "welcome_text": payload.bot_welcome_text})
    await write_log(db, "info", "admin", f"{admin.email} updated platform settings")
    return await read_settings(db, admin)


# ------------------------------------------------------------------- logs ----
@router.get("/logs", response_model=list[LogOut])
async def list_logs(db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin),
                    level: str | None = None, limit: int = Query(default=100, ge=1, le=500)):
    query = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
    if level:
        query = query.where(AuditLog.level == level)
    return list((await db.execute(query)).scalars())

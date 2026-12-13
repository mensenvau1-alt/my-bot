"""Telegram WebApp login and profile endpoints."""
from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import dev_auth_allowed, get_current_user
from app.api.serializers import referral_link, user_out
from app.core.config import settings
from app.core.security import create_token, validate_init_data
from app.db.session import get_db
from app.models import AnimeView, Favorite, User
from app.schemas import DevAuthIn, ProfileOut, TelegramAuthIn, UserStats
from app.services import referral as referral_service
from app.services.logging import write_log


router = APIRouter(prefix="/api/auth", tags=["auth"])


async def _upsert_user(db: AsyncSession, tg_user: dict, start_param: str | None) -> User:
    telegram_id = int(tg_user["id"])
    user = (await db.execute(select(User).where(User.telegram_id == telegram_id))).scalar_one_or_none()
    is_new = user is None
    if user is None:
        user = User(
            telegram_id=telegram_id,
            referral_code=await referral_service.new_referral_code(db),
        )
        db.add(user)

    user.username = tg_user.get("username") or user.username
    user.first_name = tg_user.get("first_name") or user.first_name or "Friend"
    user.last_name = tg_user.get("last_name")
    user.photo_url = tg_user.get("photo_url") or user.photo_url
    user.language_code = tg_user.get("language_code") or user.language_code
    # The interface language is only set by the user (Uzbek is the default until then).
    user.last_active_at = datetime.now(UTC)
    if telegram_id in settings.superadmins:
        user.is_admin = True
    await db.commit()
    await db.refresh(user)

    if user.is_banned:
        raise HTTPException(status.HTTP_403_FORBIDDEN, user.ban_reason or "Your account is banned")

    if is_new and start_param:
        code = start_param.strip()
        if code.startswith("ref_"):
            code = code[4:]
        referrer = (await db.execute(select(User).where(User.referral_code == code))).scalar_one_or_none()
        if referrer is not None:
            applied = await referral_service.apply_referral(db, user, referrer)
            if applied:
                await write_log(db, "info", "referral", f"User {user.telegram_id} joined via {referrer.telegram_id}")
    return user


async def _profile(db: AsyncSession, user: User) -> ProfileOut:
    favorites = (await db.execute(select(func.count(Favorite.id)).where(Favorite.user_id == user.id))).scalar_one()
    views = (await db.execute(select(func.count(AnimeView.id)).where(AnimeView.user_id == user.id))).scalar_one()
    refs = (await db.execute(select(func.count(User.id)).where(User.referred_by_id == user.id))).scalar_one()
    higher = (
        await db.execute(select(func.count(User.id)).where(User.points > user.points))
    ).scalar_one()
    link = referral_link(user, settings.bot_username)
    return ProfileOut(
        user=user_out(user),
        stats=UserStats(favorites=favorites, recently_viewed=views, referrals=refs,
                        points=user.points, rank=higher + 1),
        bot_username=settings.bot_username,
        miniapp_url=settings.miniapp_url,
        referral_link=link,
        share_link=f"https://t.me/share/url?url={link}&text=Join%20AniVerse",
    )


@router.post("/telegram")
async def telegram_login(payload: TelegramAuthIn, db: AsyncSession = Depends(get_db)):
    data = validate_init_data(payload.init_data)
    user = await _upsert_user(db, data["user"], payload.start_param or data.get("start_param"))
    token = create_token(str(user.telegram_id), "user")
    return {"access_token": token, "token_type": "bearer", "profile": await _profile(db, user)}


@router.post("/dev")
async def dev_login(payload: DevAuthIn, db: AsyncSession = Depends(get_db)):
    if not dev_auth_allowed():
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Developer login is disabled")
    user = await _upsert_user(
        db,
        {"id": payload.telegram_id, "first_name": payload.first_name, "username": f"user{payload.telegram_id}"},
        None,
    )
    token = create_token(str(user.telegram_id), "user")
    return {"access_token": token, "token_type": "bearer", "profile": await _profile(db, user)}


@router.get("/me", response_model=ProfileOut)
async def me(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await _profile(db, user)


@router.get("/status")
async def auth_status():
    return {
        "telegram_configured": bool(settings.bot_token),
        "dev_auth": dev_auth_allowed(),
        "bot_username": settings.bot_username,
    }

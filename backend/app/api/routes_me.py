"""Favorites, history, notifications, referrals and subscription checks."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user
from app.api.serializers import anime_card, notification_out
from app.db.session import get_db
from app.models import Anime, AnimeView, Favorite, Notification, User
from app.schemas import (
    FavoritesOut,
    LanguageIn,
    LeaderboardRow,
    NotificationOut,
    ReferralRow,
    SubscriptionStatus,
)

from app.services import referral as referral_service
from app.services import subscription as subscription_service
from app.services.settings import get_setting

router = APIRouter(prefix="/api", tags=["me"])


@router.get("/favorites", response_model=FavoritesOut)
async def list_favorites(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    rows = await db.execute(
        select(Favorite).where(Favorite.user_id == user.id).order_by(Favorite.created_at.desc())
        .options(selectinload(Favorite.anime).selectinload(Anime.genres))
    )
    favorites = list(rows.scalars())
    items = [anime_card(f.anime, {f.anime_id}) for f in favorites if f.anime is not None]
    return FavoritesOut(items=items, total=len(items))


@router.post("/favorites/{anime_id}", status_code=201)
async def add_favorite(anime_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    anime = await db.get(Anime, anime_id)
    if anime is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Anime not found")
    existing = (await db.execute(
        select(Favorite).where(Favorite.user_id == user.id, Favorite.anime_id == anime_id)
    )).scalar_one_or_none()
    if existing is None:
        db.add(Favorite(user_id=user.id, anime_id=anime_id))
        await db.commit()
    return {"favorite": True, "anime_id": anime_id}


@router.delete("/favorites/{anime_id}")
async def remove_favorite(anime_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    existing = (await db.execute(
        select(Favorite).where(Favorite.user_id == user.id, Favorite.anime_id == anime_id)
    )).scalar_one_or_none()
    if existing is not None:
        await db.delete(existing)
        await db.commit()
    return {"favorite": False, "anime_id": anime_id}


@router.get("/me/recent")
async def recent(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
                 limit: int = Query(default=20, ge=1, le=50)):
    rows = await db.execute(
        select(AnimeView).where(AnimeView.user_id == user.id)
        .order_by(AnimeView.viewed_at.desc()).limit(limit * 3)
    )
    seen: set[int] = set()
    items = []
    for view in rows.scalars():
        if view.anime_id in seen or view.anime is None:
            continue
        seen.add(view.anime_id)
        items.append({"viewed_at": view.viewed_at, "anime": anime_card(view.anime)})
        if len(items) >= limit:
            break
    return items


@router.get("/me/stats")
async def stats(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    favorites = (await db.execute(select(func.count(Favorite.id)).where(Favorite.user_id == user.id))).scalar_one()
    views = (await db.execute(select(func.count(AnimeView.id)).where(AnimeView.user_id == user.id))).scalar_one()
    refs = (await db.execute(select(func.count(User.id)).where(User.referred_by_id == user.id))).scalar_one()
    rank = (await db.execute(select(func.count(User.id)).where(User.points > user.points))).scalar_one() + 1
    return {"favorites": favorites, "recently_viewed": views, "referrals": refs, "points": user.points, "rank": rank}


@router.put("/me/language")
async def set_language(payload: LanguageIn, db: AsyncSession = Depends(get_db),
                      user: User = Depends(get_current_user)):
    """Save the interface language so it is remembered on the next visit."""
    user.language = payload.language
    await db.commit()
    return {"language": user.language}


@router.get("/notifications", response_model=list[NotificationOut])
async def notifications(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    rows = await db.execute(
        select(Notification).where((Notification.user_id == user.id) | (Notification.user_id.is_(None)))
        .order_by(Notification.created_at.desc()).limit(50)
    )
    return [notification_out(n) for n in rows.scalars()]


@router.get("/notifications/unread")
async def unread_count(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    count = (await db.execute(
        select(func.count(Notification.id)).where(
            ((Notification.user_id == user.id) | (Notification.user_id.is_(None))),
            Notification.is_read.is_(False),
        )
    )).scalar_one()
    return {"unread": count}


@router.post("/notifications/{notification_id}/read")
async def mark_read(notification_id: int, db: AsyncSession = Depends(get_db),
                    user: User = Depends(get_current_user)):
    note = await db.get(Notification, notification_id)
    if note is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found")
    if note.user_id not in (None, user.id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not your notification")
    if note.user_id is None:
        # Broadcast note: keep a per-user read flag by cloning it as read for this user.
        copy = Notification(user_id=user.id, kind=note.kind, title=note.title, body=note.body,
                            anime_id=note.anime_id, is_read=True)
        db.add(copy)
    else:
        note.is_read = True
    await db.commit()
    return {"ok": True}


@router.post("/notifications/read-all")
async def read_all(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    rows = await db.execute(select(Notification).where(Notification.user_id == user.id))
    for note in rows.scalars():
        note.is_read = True
    await db.commit()
    return {"ok": True}


@router.get("/me/referrals", response_model=list[ReferralRow])
async def my_referrals(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    cfg = await get_setting(db, "referral")
    rows = await referral_service.referrals_of(db, user.id)
    return [
        ReferralRow(name=r.first_name or "Friend", username=r.username,
                    joined_at=r.created_at, points=int(cfg.get("points", 25)))
        for r in rows
    ]


@router.get("/referrals/leaderboard", response_model=list[LeaderboardRow])
async def leaderboard(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    rows = await referral_service.leaderboard(db, 20)
    result = []
    for idx, (u, refs) in enumerate(rows, start=1):
        result.append(LeaderboardRow(
            rank=idx,
            name=u.first_name or "Friend",
            username=u.username,
            points=u.points,
            referrals=refs,
            is_me=u.id == user.id,
        ))
    return result


@router.get("/subscription/status", response_model=SubscriptionStatus)
async def subscription_status(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    enabled, subscribed, channels = await subscription_service.check_user(db, user.telegram_id)
    return SubscriptionStatus(mandatory=enabled, subscribed=subscribed, channels=channels)


@router.post("/subscription/check", response_model=SubscriptionStatus)
async def subscription_check(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    enabled, subscribed, channels = await subscription_service.check_user(db, user.telegram_id)
    user.is_verified = subscribed
    await db.commit()
    return SubscriptionStatus(mandatory=enabled, subscribed=subscribed, channels=channels)


@router.get("/channels")
async def required_channels(db: AsyncSession = Depends(get_db)):
    channels = await subscription_service.required_channels(db)
    return [{"id": c.id, "title": c.title, "username": c.username, "invite_link": c.invite_link} for c in channels]

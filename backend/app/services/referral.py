"""Referral codes, signup bonuses and anti-abuse checks."""
from __future__ import annotations

import secrets

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from app.services.settings import get_setting

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


async def new_referral_code(db: AsyncSession) -> str:
    for _ in range(10):
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(8))
        exists = (await db.execute(select(User.id).where(User.referral_code == code))).scalar_one_or_none()
        if exists is None:
            return code
    return secrets.token_urlsafe(6)[:10].upper()


async def referral_link(code: str, bot_username: str) -> str:
    return f"https://t.me/{bot_username}?start=ref_{code}"


async def apply_referral(db: AsyncSession, user: User, referrer: User) -> bool:
    """Link a new user to a referrer and award points. Returns True when applied."""
    if referrer.id == user.id or user.referred_by_id is not None:
        return False
    # Anti-abuse: a referrer can only be credited a limited number of times per day.
    same_day = (
        await db.execute(
            select(func.count(User.id)).where(
                User.referred_by_id == referrer.id,
                func.date(User.created_at) == func.date(user.created_at),
            )
        )
    ).scalar_one()
    if same_day >= 25:
        return False

    user.referred_by_id = referrer.id
    cfg = await get_setting(db, "referral")
    points = int(cfg.get("points", 25))
    referrer.points += points
    user.points += max(points // 5, 1)
    await db.commit()
    return True


async def referrals_of(db: AsyncSession, user_id: int) -> list[User]:
    rows = await db.execute(select(User).where(User.referred_by_id == user_id).order_by(User.created_at.desc()))
    return list(rows.scalars())


async def leaderboard(db: AsyncSession, limit: int = 20) -> list[tuple[User, int]]:
    counts = (
        select(User.referred_by_id, func.count(User.id).label("cnt"))
        .where(User.referred_by_id.is_not(None))
        .group_by(User.referred_by_id)
        .subquery()
    )
    rows = await db.execute(
        select(User, func.coalesce(counts.c.cnt, 0))
        .outerjoin(counts, counts.c.referred_by_id == User.id)
        .order_by(User.points.desc(), User.created_at.asc())
        .limit(limit)
    )
    return [(row[0], row[1]) for row in rows.all()]

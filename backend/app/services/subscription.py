"""Mandatory subscription checks."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Channel
from app.services.settings import get_setting
from app.services.telegram import is_subscribed


async def required_channels(db: AsyncSession) -> list[Channel]:
    rows = await db.execute(
        select(Channel).where(Channel.require_subscription.is_(True), Channel.is_active.is_(True))
    )
    return list(rows.scalars())


async def check_user(db: AsyncSession, telegram_id: int) -> tuple[bool, bool, list[dict]]:
    """Returns (mandatory_enabled, subscribed, channel_rows)."""
    cfg = await get_setting(db, "mandatory_subscription")
    enabled = bool(cfg.get("enabled"))
    channels = await required_channels(db)
    rows: list[dict] = []
    all_ok = True
    for ch in channels:
        status = await is_subscribed(ch.chat_id, telegram_id)
        subscribed = True if status is None and not enabled else bool(status)
        if enabled and not subscribed:
            all_ok = False
        rows.append({
            "id": ch.id,
            "title": ch.title,
            "username": ch.username,
            "invite_link": ch.invite_link,
            "subscribed": subscribed,
        })
    return enabled, (all_ok if enabled else True), rows

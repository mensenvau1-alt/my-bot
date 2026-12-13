"""Application settings stored in the database."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AppSetting

DEFAULTS: dict[str, dict] = {
    "mandatory_subscription": {"enabled": False},
    "referral": {"points": 25, "welcome_text": ""},
    "notifications": {"enabled": True},
    "bot": {"maintenance_mode": False, "welcome_text": ""},
}

SETTING_KEYS = {
    "mandatory_subscription": "mandatory_subscription",
    "referral": "referral",
    "notifications": "notifications",
    "bot": "bot",
}


async def get_setting(db: AsyncSession, key: str) -> dict:
    row = await db.get(AppSetting, key)
    if row is None:
        return dict(DEFAULTS.get(key, {}))
    return {**DEFAULTS.get(key, {}), **(row.value or {})}


async def set_setting(db: AsyncSession, key: str, value: dict) -> dict:
    row = await db.get(AppSetting, key)
    merged = {**DEFAULTS.get(key, {}), **(row.value if row else {}), **value}
    if row is None:
        row = AppSetting(key=key, value=merged)
        db.add(row)
    else:
        row.value = merged
    await db.commit()
    return merged


async def ensure_defaults(db: AsyncSession) -> None:
    existing = (await db.execute(select(AppSetting.key))).scalars().all()
    for key, value in DEFAULTS.items():
        if key not in existing:
            db.add(AppSetting(key=key, value=dict(value)))
    await db.commit()

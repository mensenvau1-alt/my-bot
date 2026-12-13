"""Authentication dependencies."""
from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import decode_token
from app.db.session import get_db
from app.models import AdminUser, User


def _extract_bearer(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1]


async def get_current_user(
    db: AsyncSession = Depends(get_db),
    authorization: str | None = Header(default=None),
    x_telegram_init_data: str | None = Header(default=None),
) -> User:
    token = _extract_bearer(authorization)
    if not token and x_telegram_init_data:
        payload = decode_token(x_telegram_init_data, "user")
        token = x_telegram_init_data
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing credentials")
    payload = decode_token(token, "user")
    user = (await db.execute(select(User).where(User.telegram_id == int(payload["sub"])))).scalar_one_or_none()
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
    if user.is_banned:
        raise HTTPException(status.HTTP_403_FORBIDDEN, user.ban_reason or "Your account is banned")
    return user


async def get_optional_user(
    db: AsyncSession = Depends(get_db),
    authorization: str | None = Header(default=None),
) -> User | None:
    token = _extract_bearer(authorization)
    if not token:
        return None
    try:
        payload = decode_token(token, "user")
    except HTTPException:
        return None
    return (await db.execute(select(User).where(User.telegram_id == int(payload["sub"])))).scalar_one_or_none()


async def get_current_admin(
    db: AsyncSession = Depends(get_db),
    authorization: str | None = Header(default=None),
) -> AdminUser:
    token = _extract_bearer(authorization)
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing admin token")
    payload = decode_token(token, "admin")
    admin = await db.get(AdminUser, int(payload["sub"]))
    if admin is None or not admin.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin account is inactive")
    return admin


def require_role(*roles: str):
    async def checker(admin: AdminUser = Depends(get_current_admin)) -> AdminUser:
        if admin.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return admin

    return checker


superadmin_only = require_role("superadmin")


def dev_auth_allowed() -> bool:
    return settings.dev_auth and not settings.is_production

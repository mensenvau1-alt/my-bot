"""Audit / error log helper."""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog


async def write_log(db: AsyncSession, level: str, source: str, message: str, meta: dict | None = None) -> None:
    db.add(AuditLog(level=level, source=source, message=message[:4000], meta=meta))
    await db.commit()

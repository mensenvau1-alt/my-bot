"""Anime helpers shared by the API and the admin bot flow."""
from __future__ import annotations

import re
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Anime


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (value or "").lower()).strip("-")
    return slug[:150] or uuid.uuid4().hex[:8]


async def unique_slug(db: AsyncSession, title: str, exclude_id: int | None = None) -> str:
    base = slugify(title)
    candidate = base
    attempt = 1
    while True:
        query = select(Anime.id).where(Anime.slug == candidate)
        if exclude_id:
            query = query.where(Anime.id != exclude_id)
        if (await db.execute(query)).scalar_one_or_none() is None:
            return candidate
        attempt += 1
        candidate = f"{base}-{attempt}"

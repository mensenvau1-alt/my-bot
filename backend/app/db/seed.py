"""Idempotent demo seed: genres, anime, episodes, admin account."""
from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import hash_password
from app.models import AdminUser, Anime, AnimeView, Episode, Favorite, Genre, User

log = logging.getLogger(__name__)

GENRES = [
    ("Action", "action", "⚔️"), ("Adventure", "adventure", "🗺"), ("Fantasy", "fantasy", "✨"),
    ("Sci-Fi", "sci-fi", "🚀"), ("Romance", "romance", "💗"), ("Slice of Life", "slice-of-life", "🌸"),
    ("Comedy", "comedy", "😂"), ("Drama", "drama", "🎭"), ("Mystery", "mystery", "🕵️"),
    ("Supernatural", "supernatural", "👻"), ("Sports", "sports", "🏐"), ("Mecha", "mecha", "🤖"),
]

SERIES = [
    {
        "slug": "crimson-blade-akari", "title": "Crimson Blade: Akari", "alt_title": "Kurenai no Ken",
        "poster": "/uploads/seed/crimson-blade.jpg", "year": 2025, "rating": 9.1, "status": "ongoing",
        "genres": ["action", "fantasy", "supernatural"], "episodes_total": 12, "views": 4820,
        "studio": "Studio Hoshi", "age_rating": "16+", "language": "Japanese",
        "description": "Akari is the last blade keeper of a city that forgot its gods. When a crimson comet "
                       "wakes the old spirits, she must choose between the family she lost and the city she protects.",
        "episodes": ["The Comet Wakes", "Blade of Ash", "Rooftop Duel", "The Forgotten Shrine",
                     "Crimson Oath", "A Sister's Shadow"],
    },
    {
        "slug": "neon-tides", "title": "Neon Tides", "alt_title": "Neon no Shio",
        "poster": "/uploads/seed/neon-tides.jpg", "year": 2024, "rating": 8.7, "status": "completed",
        "genres": ["sci-fi", "mecha", "action"], "episodes_total": 24, "views": 7311,
        "studio": "Orbit Works", "age_rating": "13+", "language": "Japanese",
        "description": "In a floating city above a drowned coast, a young pilot discovers that the tide "
                       "machines keeping her home alive are also feeding something beneath the waves.",
        "episodes": ["Low Tide", "White Unit", "Signal Bloom", "The Drowned District", "Salt and Steel",
                     "Above the Currents", "Last Launch"],
    },
    {
        "slug": "sakura-academy", "title": "Sakura Academy", "alt_title": "Sakura Gakuen",
        "poster": "/uploads/seed/sakura-academy.jpg", "year": 2023, "rating": 8.4, "status": "completed",
        "genres": ["romance", "slice-of-life", "comedy"], "episodes_total": 12, "views": 5230,
        "studio": "Petal Animation", "age_rating": "All ages", "language": "Japanese",
        "description": "Two students meet on the rooftop where the school's oldest sakura tree blooms only "
                       "once every four years. Between exams and festivals, they learn how short spring really is.",
        "episodes": ["First Bloom", "Club Room 4B", "Rainy Season", "Festival Lights", "Confession Practice",
                     "One More Spring"],
    },
    {
        "slug": "hollow-requiem", "title": "Hollow Requiem", "alt_title": "Kyo no Chinkonka",
        "poster": "/uploads/seed/hollow-requiem.jpg", "year": 2025, "rating": 9.3, "status": "ongoing",
        "genres": ["mystery", "supernatural", "drama"], "episodes_total": 10, "views": 8890,
        "studio": "Lantern Frame", "age_rating": "16+", "language": "Japanese",
        "description": "A ghost hunter with a lantern that burns memories takes on a commission in a city "
                       "where the dead refuse to leave. Each spirit he frees costs him a piece of his past.",
        "episodes": ["The Lantern", "Cathedral of Salt", "Names in the Wall", "The Ember Room",
                     "Requiem for a Stranger"],
    },
    {
        "slug": "starfall-odyssey", "title": "Starfall Odyssey", "alt_title": "Ryusei no Tabi",
        "poster": "/uploads/seed/starfall-odyssey.jpg", "year": 2026, "rating": 8.9, "status": "upcoming",
        "genres": ["adventure", "sci-fi", "drama"], "episodes_total": 12, "views": 2140,
        "studio": "Nebula Line", "age_rating": "13+", "language": "Japanese",
        "description": "A salvage crew answers a distress call from a nebula that should not exist. What "
                       "they find there rewrites every map they own — and the story of their captain.",
        "episodes": ["Departure Deck", "The Quiet Nebula", "Signal from Nowhere"],
    },
    {
        "slug": "ramen-days", "title": "Ramen Days", "alt_title": "Menya no Hibi",
        "poster": "/uploads/seed/ramen-days.jpg", "year": 2022, "rating": 8.1, "status": "completed",
        "genres": ["comedy", "slice-of-life"], "episodes_total": 24, "views": 3320,
        "studio": "Warm Bowl Studio", "age_rating": "All ages", "language": "Japanese",
        "description": "A late-night ramen shop becomes the second home of a broke student, a retired idol "
                       "and a very serious salaryman. Every bowl comes with a story.",
        "episodes": ["Miso Midnight", "The Regular", "Extra Chashu", "Closed for Rain", "Last Train Bowl",
                     "Shoyu Sunrise", "One More Bowl"],
    },
]


async def seed_data(db: AsyncSession) -> None:
    # Genres
    existing_genres = {g.slug: g for g in (await db.execute(select(Genre))).scalars()}
    for name, slug, emoji in GENRES:
        if slug not in existing_genres:
            genre = Genre(name=name, slug=slug, emoji=emoji)
            db.add(genre)
            existing_genres[slug] = genre
    await db.commit()

    # Anime + episodes
    existing_slugs = set((await db.execute(select(Anime.slug))).scalars())
    for idx, item in enumerate(SERIES):
        if item["slug"] in existing_slugs:
            continue
        anime = Anime(
            slug=item["slug"], title=item["title"], alt_title=item["alt_title"],
            description=item["description"], poster_url=item["poster"], cover_url=item["poster"],
            year=item["year"], rating=item["rating"], episodes_total=item["episodes_total"],
            status=item["status"], language=item["language"],
            dubbing_languages=item.get("dubbing", ["uz"]), studio=item["studio"],
            age_rating=item["age_rating"], subtitle_languages=["English", "Spanish", "Arabic", "French"],
            views_count=item["views"], is_published=True,
            genres=[existing_genres[g] for g in item["genres"] if g in existing_genres],
        )
        for n, title in enumerate(item["episodes"], start=1):
            anime.episodes.append(Episode(
                number=n, title=title, duration=24,
                description=f"Episode {n} of {item['title']}.",
                air_date=datetime(2025, 1, 1, tzinfo=UTC) + timedelta(days=(idx * 10) + n * 7),
                is_published=item["status"] != "upcoming",
            ))
        db.add(anime)
    await db.commit()

    # Welcome inbox notifications (only when the inbox is empty)
    from sqlalchemy import func

    from app.models import Notification

    existing_notes = (await db.execute(select(func.count(Notification.id)))).scalar_one()
    if existing_notes == 0:
        db.add(Notification(
            user_id=None, kind="system", title="Welcome to AniVerse 🎉",
            body="Browse the catalog, save favorites and invite friends to earn points.",
        ))
        for slug, item in ((s["slug"], s) for s in SERIES[:3]):
            anime_row = (await db.execute(select(Anime).where(Anime.slug == slug))).scalar_one_or_none()
            if anime_row is not None:
                db.add(Notification(
                    user_id=None, kind="anime", title=f"New anime: {item['title']}",
                    body=item["description"][:240], anime_id=anime_row.id,
                ))
        await db.commit()

    # Admin account from environment
    if settings.admin_email and settings.admin_password:
        email = settings.admin_email.lower()
        admin = (await db.execute(select(AdminUser).where(AdminUser.email == email))).scalar_one_or_none()
        if admin is None:
            db.add(AdminUser(email=email, password_hash=hash_password(settings.admin_password),
                             name="Platform admin", role="superadmin"))
            await db.commit()

    log.info("Seed check complete")

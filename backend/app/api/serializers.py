"""Model -> schema helpers shared by routes."""
from __future__ import annotations

from app.core.config import settings
from app.models import Anime, Episode, Notification, User
from app.schemas import AnimeCard, AnimeDetail, EpisodeOut, GenreOut, NotificationOut, UserOut


def user_out(user: User) -> UserOut:
    return UserOut.model_validate(user)


def anime_card(anime: Anime, favorite_ids: set[int] | None = None) -> AnimeCard:
    return AnimeCard(
        id=anime.id,
        slug=anime.slug,
        title=anime.title,
        alt_title=anime.alt_title,
        poster_url=anime.poster_url,
        year=anime.year,
        rating=anime.rating,
        episodes_total=anime.episodes_total,
        status=anime.status,
        dubbing_languages=list(anime.dubbing_languages or []),
        genres=[GenreOut.model_validate(g) for g in anime.genres],
        is_favorite=bool(favorite_ids and anime.id in favorite_ids),
    )


def episode_out(episode: Episode) -> EpisodeOut:
    data = EpisodeOut.model_validate(episode)
    if episode.telegram_file_id:
        data.telegram_link = f"https://t.me/{settings.bot_username}?start=ep_{episode.id}"
    return data


def anime_detail(anime: Anime, favorite_ids: set[int] | None = None) -> AnimeDetail:
    base = anime_card(anime, favorite_ids).model_dump()
    return AnimeDetail(
        **base,
        description=anime.description,
        cover_url=anime.cover_url,
        language=anime.language,
        subtitle_languages=anime.subtitle_languages or [],
        age_rating=anime.age_rating,
        studio=anime.studio,
        legal_source_url=anime.legal_source_url,
        views_count=anime.views_count,
        episodes=[episode_out(e) for e in sorted(anime.episodes, key=lambda e: e.number)],
        created_at=anime.created_at,
    )


def notification_out(note: Notification) -> NotificationOut:
    return NotificationOut.model_validate(note)


def referral_link(user: User, bot_username: str) -> str:
    return f"https://t.me/{bot_username}?start=ref_{user.referral_code}"

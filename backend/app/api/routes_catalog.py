"""Public catalog: home feed, browse, search, genres, anime details."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_optional_user
from app.api.serializers import anime_card, anime_detail, episode_out
from app.db.session import get_db
from app.i18n import DUBBING_LANGUAGES
from app.models import Anime, AnimeView, Episode, Favorite, Genre, User, anime_genres
from app.schemas import AnimeDetail, EpisodeOut, FilterOptions, GenreWithCount, Page


router = APIRouter(prefix="/api", tags=["catalog"])


async def _favorite_ids(db: AsyncSession, user: User | None) -> set[int]:
    if user is None:
        return set()
    rows = await db.execute(select(Favorite.anime_id).where(Favorite.user_id == user.id))
    return set(rows.scalars())


def _base_query():
    return (
        select(Anime)
        .where(Anime.is_published.is_(True))
        .options(selectinload(Anime.genres), selectinload(Anime.episodes))
    )


@router.get("/anime", response_model=Page)
async def list_anime(
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(get_optional_user),
    q: str | None = Query(default=None, max_length=120),
    genre: str | None = Query(default=None, max_length=64),
    year: int | None = Query(default=None, ge=1960, le=2100),
    status_filter: str | None = Query(default=None, alias="status", pattern="^(ongoing|completed|upcoming)$"),
    dubbing: str | None = Query(default=None, pattern="^(uz|ru|ja|en)$"),
    sort: str = Query(default="popular", pattern="^(popular|rating|newest|title)$"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=12, ge=1, le=48),
):
    query = _base_query()
    count_query = select(func.count(func.distinct(Anime.id))).where(Anime.is_published.is_(True))

    if q:
        like = f"%{q.strip()}%"
        cond = or_(Anime.title.ilike(like), Anime.alt_title.ilike(like), Anime.description.ilike(like))
        query = query.where(cond)
        count_query = count_query.where(cond)
    if year:
        query = query.where(Anime.year == year)
        count_query = count_query.where(Anime.year == year)
    if dubbing:
        # Works on SQLite and PostgreSQL: the JSON column is searched as text.
        dub_cond = cast(Anime.dubbing_languages, String).like(f'%"{dubbing}"%')
        query = query.where(dub_cond)
        count_query = count_query.where(dub_cond)
    if status_filter:
        query = query.where(Anime.status == status_filter)
        count_query = count_query.where(Anime.status == status_filter)
    if genre:
        genre_row = (
            await db.execute(select(Genre).where(or_(Genre.slug == genre, Genre.name.ilike(genre))))
        ).scalar_one_or_none()
        if genre_row is None:
            return Page(items=[], total=0, page=page, limit=limit, pages=0)
        sub = select(anime_genres.c.anime_id).where(anime_genres.c.genre_id == genre_row.id)
        query = query.where(Anime.id.in_(sub))
        count_query = count_query.where(Anime.id.in_(sub))

    order = {
        "popular": Anime.views_count.desc(),
        "rating": Anime.rating.desc(),
        "newest": Anime.created_at.desc(),
        "title": Anime.title.asc(),
    }[sort]
    total = (await db.execute(count_query)).scalar_one()
    rows = await db.execute(query.order_by(order).offset((page - 1) * limit).limit(limit))
    favs = await _favorite_ids(db, user)
    items = [anime_card(a, favs) for a in rows.scalars().unique()]
    pages = (total + limit - 1) // limit
    return Page(items=items, total=total, page=page, limit=limit, pages=pages)


@router.get("/home")
async def home_feed(db: AsyncSession = Depends(get_db), user: User | None = Depends(get_optional_user)):
    favs = await _favorite_ids(db, user)
    published = Anime.is_published.is_(True)

    featured_rows = await db.execute(
        _base_query().where(published).order_by(Anime.rating.desc(), Anime.views_count.desc()).limit(5)
    )
    trending_rows = await db.execute(_base_query().where(published).order_by(Anime.views_count.desc()).limit(10))
    new_rows = await db.execute(_base_query().where(published).order_by(Anime.created_at.desc()).limit(10))
    genre_counts = await db.execute(
        select(Genre, func.count(anime_genres.c.anime_id))
        .join(anime_genres, anime_genres.c.genre_id == Genre.id, isouter=True)
        .group_by(Genre.id).order_by(func.count(anime_genres.c.anime_id).desc()).limit(10)
    )

    recent: list[AnimeView] = []
    if user is not None:
        rows = await db.execute(
            select(AnimeView).where(AnimeView.user_id == user.id).order_by(AnimeView.viewed_at.desc()).limit(30)
        )
        seen: set[int] = set()
        for view in rows.scalars():
            if view.anime_id in seen or view.anime is None:
                continue
            seen.add(view.anime_id)
            recent.append(view)

    return {
        "featured": [anime_detail(a, favs) for a in featured_rows.scalars().unique()],
        "trending": [anime_card(a, favs) for a in trending_rows.scalars().unique()],
        "new_releases": [anime_card(a, favs) for a in new_rows.scalars().unique()],
        "continue_watching": [anime_card(v.anime, favs) for v in recent[:10]],
        "genres": [GenreWithCount(id=g.id, name=g.name, slug=g.slug, emoji=g.emoji, count=c)
                   for g, c in genre_counts.all()],
    }


@router.get("/genres", response_model=list[GenreWithCount])
async def list_genres(db: AsyncSession = Depends(get_db)):
    rows = await db.execute(
        select(Genre, func.count(anime_genres.c.anime_id))
        .join(anime_genres, anime_genres.c.genre_id == Genre.id, isouter=True)
        .group_by(Genre.id).order_by(Genre.name)
    )
    return [GenreWithCount(id=g.id, name=g.name, slug=g.slug, emoji=g.emoji, count=c) for g, c in rows.all()]


@router.get("/filters", response_model=FilterOptions)
async def filters(db: AsyncSession = Depends(get_db)):
    genres = await list_genres(db)
    years = list((await db.execute(
        select(Anime.year).where(Anime.is_published.is_(True)).distinct().order_by(Anime.year.desc())
    )).scalars())
    used = set()
    for values in (await db.execute(select(Anime.dubbing_languages))).scalars():
        used.update(v for v in (values or []) if v in DUBBING_LANGUAGES)
    return FilterOptions(genres=genres, years=years, statuses=["ongoing", "completed", "upcoming"],
                         dubbing_languages=[c for c in DUBBING_LANGUAGES if c in used])


@router.get("/search/suggest")
async def suggest(q: str = Query(min_length=1, max_length=60), db: AsyncSession = Depends(get_db)):
    rows = await db.execute(
        select(Anime.id, Anime.slug, Anime.title, Anime.poster_url, Anime.year)
        .where(Anime.is_published.is_(True), or_(Anime.title.ilike(f"%{q}%"), Anime.alt_title.ilike(f"%{q}%")))
        .order_by(Anime.rating.desc()).limit(8)
    )
    return [{"id": r[0], "slug": r[1], "title": r[2], "poster_url": r[3], "year": r[4]} for r in rows.all()]


@router.get("/anime/{slug}", response_model=AnimeDetail)
async def get_anime(slug: str, db: AsyncSession = Depends(get_db), user: User | None = Depends(get_optional_user)):
    condition = Anime.id == int(slug) if slug.isdigit() else None
    query = _base_query().where(or_(Anime.slug == slug, condition) if condition is not None else Anime.slug == slug)
    row = await db.execute(query)
    anime = row.scalars().unique().first()
    if anime is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Anime not found")

    anime.views_count = (anime.views_count or 0) + 1
    if user is not None:
        recent = (await db.execute(
            select(AnimeView).where(AnimeView.user_id == user.id, AnimeView.anime_id == anime.id)
            .order_by(AnimeView.viewed_at.desc()).limit(1)
        )).scalars().first()
        viewed_at = recent.viewed_at if recent is not None else None
        if viewed_at is not None and viewed_at.tzinfo is None:  # SQLite returns naive timestamps
            viewed_at = viewed_at.replace(tzinfo=UTC)
        if viewed_at is None or viewed_at < datetime.now(UTC) - timedelta(minutes=30):
            db.add(AnimeView(user_id=user.id, anime_id=anime.id))
        else:
            recent.viewed_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(anime, ["genres", "episodes"])
    favs = await _favorite_ids(db, user)
    return anime_detail(anime, favs)


@router.get("/anime/{slug}/episodes", response_model=list[EpisodeOut])
async def anime_episodes(slug: str, db: AsyncSession = Depends(get_db)):
    anime = (await db.execute(select(Anime).where(Anime.slug == slug))).scalar_one_or_none()
    if anime is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Anime not found")
    rows = await db.execute(
        select(Episode).where(Episode.anime_id == anime.id, Episode.is_published.is_(True)).order_by(Episode.number)
    )
    return [episode_out(e) for e in rows.scalars()]


@router.get("/episodes/{episode_id}", response_model=EpisodeOut)
async def get_episode(episode_id: int, db: AsyncSession = Depends(get_db)):
    episode = await db.get(Episode, episode_id)
    if episode is None or not episode.is_published:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Episode not found")
    return episode_out(episode)

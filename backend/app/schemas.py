"""Pydantic schemas for requests and responses."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------- auth / users
class TelegramAuthIn(BaseModel):
    init_data: str = Field(min_length=1, max_length=8192)
    start_param: str | None = Field(default=None, max_length=64)


class DevAuthIn(BaseModel):
    telegram_id: int = 100000001
    first_name: str = "Guest"


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class GenreOut(ORMModel):
    id: int
    name: str
    slug: str
    emoji: str | None = None


class LanguageIn(BaseModel):
    language: str = Field(pattern="^(uz|ru|en)$")


class UserOut(ORMModel):
    id: int
    telegram_id: int
    username: str | None
    first_name: str
    last_name: str | None
    photo_url: str | None
    language: str | None = None
    referral_code: str
    points: int
    is_banned: bool
    is_admin: bool
    created_at: datetime


class UserStats(BaseModel):
    favorites: int
    recently_viewed: int
    referrals: int
    points: int
    rank: int


class ProfileOut(BaseModel):
    user: UserOut
    stats: UserStats
    bot_username: str
    miniapp_url: str
    referral_link: str
    share_link: str


# ---------------------------------------------------------------- anime
class EpisodeOut(ORMModel):
    id: int
    number: int
    title: str
    description: str | None
    thumbnail_url: str | None
    video_url: str | None
    duration: int
    air_date: datetime | None
    is_published: bool
    storage: str = "url"
    telegram_media_kind: str | None = None
    telegram_file_name: str | None = None
    telegram_file_size: int | None = None
    has_telegram_video: bool = False
    # Deep link that opens the bot and sends the video by file_id inside Telegram.
    telegram_link: str | None = None


class AnimeCard(ORMModel):
    id: int
    slug: str
    title: str
    alt_title: str | None
    poster_url: str | None
    year: int
    rating: float
    episodes_total: int
    status: str
    dubbing_languages: list[str] = []
    genres: list[GenreOut] = []
    is_favorite: bool = False


class AnimeDetail(AnimeCard):
    description: str
    cover_url: str | None
    language: str
    subtitle_languages: list[str] = []
    age_rating: str | None
    studio: str | None
    legal_source_url: str | None
    views_count: int
    episodes: list[EpisodeOut] = []
    created_at: datetime


class Page(BaseModel):
    items: list[AnimeCard]
    total: int
    page: int
    limit: int
    pages: int


class GenreWithCount(GenreOut):
    count: int


class FilterOptions(BaseModel):
    genres: list[GenreWithCount]
    years: list[int]
    statuses: list[str]
    dubbing_languages: list[str] = []


# ---------------------------------------------------------------- admin anime
class EpisodeIn(BaseModel):
    number: int = Field(ge=0, le=5000)
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    thumbnail_url: str | None = None
    video_url: str | None = None
    duration: int = Field(default=24, ge=1, le=600)
    air_date: datetime | None = None
    is_published: bool = True
    announce: bool = False


class AnimeIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    slug: str | None = Field(default=None, max_length=160)
    alt_title: str | None = None
    description: str = ""
    poster_url: str | None = None
    cover_url: str | None = None
    year: int = Field(default=2024, ge=1960, le=2100)
    rating: float = Field(default=0, ge=0, le=10)
    episodes_total: int = Field(default=0, ge=0, le=10000)
    status: str = Field(default="ongoing", pattern="^(ongoing|completed|upcoming)$")
    language: str = "Japanese"
    dubbing_languages: list[str] = []
    subtitle_languages: list[str] = []
    age_rating: str | None = None
    studio: str | None = None
    legal_source_url: str | None = None
    is_published: bool = True
    genre_ids: list[int] = []
    auto_post: bool = False


class AdminAnimeOut(AnimeDetail):
    pass


# ---------------------------------------------------------------- admin misc
class GenreIn(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    slug: str | None = Field(default=None, max_length=64)
    emoji: str | None = Field(default=None, max_length=8)


class ChannelIn(BaseModel):
    chat_id: str = Field(min_length=2, max_length=64)
    title: str = Field(min_length=1, max_length=200)
    username: str | None = None
    invite_link: str | None = None
    require_subscription: bool = False
    auto_post: bool = False
    is_active: bool = True


class ChannelOut(ORMModel):
    id: int
    chat_id: str
    title: str
    username: str | None
    invite_link: str
    require_subscription: bool
    auto_post: bool
    is_active: bool
    created_at: datetime


class ScheduleIn(BaseModel):
    anime_id: int
    channel_ids: list[int]
    scheduled_at: datetime | None = None


class ChannelPostOut(ORMModel):
    id: int
    anime_id: int | None
    channel_id: int
    kind: str
    status: str
    message_id: int | None
    scheduled_at: datetime | None
    sent_at: datetime | None
    error: str | None
    created_at: datetime


class BroadcastIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    image_url: str | None = None
    only_active: bool = True


class BroadcastOut(ORMModel):
    id: int
    text: str
    image_url: str | None
    status: str
    sent_count: int
    failed_count: int
    created_by: str | None
    created_at: datetime


class AdminLoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=160)
    password: str = Field(min_length=6, max_length=128)


class AdminOut(ORMModel):
    id: int
    email: str
    name: str
    role: str


class AdminMeOut(BaseModel):
    admin: AdminOut
    access_token: str | None = None


class AdminUserOut(UserOut):
    referrer_name: str | None = None
    views: int = 0


class SettingsIn(BaseModel):
    mandatory_subscription: bool = False
    referral_points: int = Field(default=25, ge=0, le=100000)
    referral_welcome_text: str = ""
    notifications_enabled: bool = True
    maintenance_mode: bool = False
    bot_welcome_text: str = ""


class SettingsOut(SettingsIn):
    bot_username: str = ""
    bot_configured: bool = False


class DashboardStats(BaseModel):
    total_users: int
    active_users: int
    new_users_today: int
    banned_users: int
    total_anime: int
    total_episodes: int
    total_favorites: int
    total_views: int
    total_channels: int
    scheduled_posts: int
    sent_posts: int
    top_anime: list[dict]
    signups_7d: list[dict]
    recent_users: list[dict]


class SubscriptionStatus(BaseModel):
    mandatory: bool
    subscribed: bool
    channels: list[dict]


class LogOut(ORMModel):
    id: int
    level: str
    source: str
    message: str
    meta: dict | None
    created_at: datetime


class NotificationOut(ORMModel):
    id: int
    kind: str
    title: str
    body: str
    anime_id: int | None
    is_read: bool
    created_at: datetime


class LeaderboardRow(BaseModel):
    rank: int
    name: str
    username: str | None
    points: int
    referrals: int
    is_me: bool = False


class ReferralRow(BaseModel):
    name: str
    username: str | None
    joined_at: datetime
    points: int


class FavoritesOut(BaseModel):
    items: list[AnimeCard]
    total: int

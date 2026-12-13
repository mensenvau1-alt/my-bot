"""Application settings loaded from environment variables."""
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    app_name: str = "AniVerse"
    debug: bool = True
    backend_url: str = "http://localhost:8000"
    miniapp_url: str = "http://localhost:3000"
    admin_url: str = "http://localhost:3001"
    # Interface languages: Uzbek (default), Russian, English.
    default_language: str = "uz"
    supported_languages: str = "uz,ru,en"

    secret_key: str = "dev-insecure-secret-change-me"
    dev_auth: bool = True
    dev_telegram_id: int = 100000001
    admin_email: str = ""
    admin_password: str = ""

    bot_token: str = ""
    bot_username: str = "AniVerse_dubbing_bot"
    webhook_secret: str = "dev-webhook-secret"
    bot_polling: bool = False
    superadmin_ids: str = ""
    # Optional self-hosted Bot API server (https://github.com/tdlib/telegram-bot-api)
    # Set it to raise the 50 MB cloud limit up to 2000 MB.
    telegram_local_api_url: str = ""
    # Max size of a video stored by the bot. The bot never uploads the file: it stores the
    # Telegram file_id and replays it, so Telegram's 50 MB upload rule does not apply.
    # Telegram keeps files up to 2000 MB.
    video_max_mb: int = 2000

    database_url: str = "sqlite+aiosqlite:///./animeverse.db"
    redis_url: str = ""

    upload_dir: str = "./uploads"
    max_upload_mb: int = 8
    rate_limit_per_minute: int = 120

    @field_validator("database_url", mode="after")
    @classmethod
    def _async_database_url(cls, value: str) -> str:
        """Hosts such as Railway give postgres:// URLs; SQLAlchemy needs the async driver."""
        if value.startswith("postgres://"):
            return "postgresql+asyncpg://" + value[len("postgres://"):]
        if value.startswith("postgresql://"):
            return "postgresql+asyncpg://" + value[len("postgresql://"):]
        return value

    @field_validator("bot_username", mode="after")
    @classmethod
    def _clean_bot_username(cls, value: str) -> str:
        """Allow BOT_USERNAME with or without a leading @; links must not contain it."""
        return value.strip().lstrip("@")

    @property
    def miniapp_is_public(self) -> bool:
        """Telegram rejects localhost and plain HTTP URLs in buttons and the menu."""
        host = self.miniapp_url.strip().lower()
        if not host.startswith("https://"):
            return False
        return not any(part in host for part in ("localhost", "127.0.0.1", "0.0.0.0"))

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    @property
    def superadmins(self) -> set[int]:
        return {int(x.strip()) for x in self.superadmin_ids.split(",") if x.strip().isdigit()}

    @property
    def video_limit_mb(self) -> int:
        """Size cap for one video. Telegram stores files up to 2000 MB."""
        return max(1, min(self.video_max_mb, 2000))


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

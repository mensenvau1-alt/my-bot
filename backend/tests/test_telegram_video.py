"""Telegram video intake: metadata, duplicate handling, API output and playback."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

from app.bot.media import extract_media
from app.bot.playback import episode_caption, send_episode_video
from app.models import Anime, Episode
from app.services import episodes as episode_service
from app.services.episodes import TelegramMedia, parse_episode_start


def run(coro):
    return asyncio.run(coro)


def _media(number=1, kind="video"):
    return TelegramMedia(
        file_id=f"FILE_ID_{number}",
        file_unique_id=f"UNIQUE_{number}",
        media_kind=kind,
        file_name=f"episode-{number}.mp4",
        mime_type="video/mp4",
        file_size=12 * 1024 * 1024,
        duration=1450,
        width=1920,
        height=1080,
        thumbnail_file_id="THUMB_ID",
    )


def _create_anime(title="Video Test Anime"):
    from app.db.session import SessionLocal

    async def inner():
        async with SessionLocal() as db:
            anime = Anime(slug=f"video-test-{title.lower().replace(' ', '-')}", title=title,
                          year=2025, rating=8.0, status="ongoing", is_published=True)
            db.add(anime)
            await db.commit()
            await db.refresh(anime)
            return anime.id

    return run(inner())


def test_next_number_skips_existing():
    from app.db.session import SessionLocal

    anime_id = _create_anime("Numbering Anime")

    async def inner():
        async with SessionLocal() as db:
            anime = await db.get(Anime, anime_id)
            first, dup = await episode_service.save_telegram_episode(db, anime, _media(1), number=1)
            assert first.number == 1 and dup is None
            assert await episode_service.next_number(db, anime_id, 1) == 2

            # A duplicate request must not fail or overwrite; it moves to the next free number.
            second, duplicate = await episode_service.save_telegram_episode(db, anime, _media(2), number=1)
            assert second.number == 2
            assert duplicate == 1
            assert second.storage == "telegram"
            assert second.telegram_file_id == "FILE_ID_2"
            await db.refresh(anime)
            assert anime.episodes_total == 2
            return first.id, second.id

    run(inner())


def test_episode_api_exposes_telegram_video(client):
    anime_id = _create_anime("Api Video Anime")
    episode_id = None

    async def attach():
        from app.db.session import SessionLocal

        async with SessionLocal() as db:
            anime = await db.get(Anime, anime_id)
            episode, _ = await episode_service.save_telegram_episode(db, anime, _media(1), number=1)
            return episode.id, anime.slug

    episode_id, slug = run(attach())
    detail = client.get(f"/api/anime/{slug}").json()
    ep = next(e for e in detail["episodes"] if e["id"] == episode_id)
    assert ep["storage"] == "telegram"
    assert ep["has_telegram_video"] is True
    assert ep["telegram_file_size"] == 12 * 1024 * 1024
    assert ep["telegram_link"].endswith(f"start=ep_{episode_id}")
    assert "telegram_file_id" not in ep  # never expose raw file ids publicly


def test_parse_episode_start():
    assert parse_episode_start("ep_42") == 42
    assert parse_episode_start("ep_") is None
    assert parse_episode_start("ref_ABC") is None
    assert parse_episode_start(None) is None


def test_extract_media_from_video():
    video = SimpleNamespace(
        file_id="VID", file_unique_id="UNIQ", file_name="a.mp4", mime_type="video/mp4",
        file_size=5 * 1024 * 1024, duration=1440, width=1280, height=720,
        thumbnail=SimpleNamespace(file_id="THUMB"),
    )
    message = SimpleNamespace(video=video, document=None, animation=None, forward_origin=None)
    media, error = extract_media(message)
    assert error is None
    assert media.file_id == "VID"
    assert media.duration == 1440
    assert media.thumbnail_file_id == "THUMB"


def test_extract_media_from_forwarded_document():
    document = SimpleNamespace(file_id="DOC", file_unique_id="DUNIQ", file_name="episode.mkv",
                               mime_type="application/octet-stream", file_size=1024)
    message = SimpleNamespace(video=None, document=document, animation=None, forward_origin=object())
    media, error = extract_media(message)
    assert error is None
    assert media.media_kind == "document"


def test_extract_media_rejects_wrong_format_and_oversize():
    message = SimpleNamespace(
        video=None, document=SimpleNamespace(file_id="X", file_unique_id="Y", file_name="cover.jpg",
                                             mime_type="image/jpeg", file_size=1024),
        animation=None, forward_origin=None,
    )
    media, error = extract_media(message)
    assert media is None and "video emas" in error

    # Telegram stores files up to 2000 MB and the bot only saves the file_id.
    big_video = SimpleNamespace(
        file_id="BIG", file_unique_id="BIGU", file_name="huge.mp4", mime_type="video/mp4",
        file_size=2500 * 1024 * 1024, duration=60, width=1, height=1, thumbnail=None,
    )
    media, error = extract_media(SimpleNamespace(video=big_video, document=None, animation=None,
                                                 forward_origin=None))
    assert media is None and "juda katta" in error


def test_extract_media_accepts_large_video():
    # 1.5 GB is above the 50 MB upload rule, but no upload happens: only the file_id is stored.
    large = SimpleNamespace(
        file_id="LARGE", file_unique_id="LARGEU", file_name="episode.mp4", mime_type="video/mp4",
        file_size=1500 * 1024 * 1024, duration=5400, width=1920, height=1080, thumbnail=None,
    )
    media, error = extract_media(SimpleNamespace(video=large, document=None, animation=None,
                                                 forward_origin=None))
    assert error is None
    assert media.file_size == 1500 * 1024 * 1024


def test_extract_media_protected_forward():
    message = SimpleNamespace(video=None, document=None, animation=None, forward_origin=object())
    media, error = extract_media(message)
    assert media is None
    assert "himoyalangan" in error


class FakeBot:
    def __init__(self, fail: bool = False):
        self.fail = fail
        self.calls: list[tuple] = []
        self.messages: list[str] = []

    async def send_video(self, chat_id, file_id, **kwargs):
        if self.fail:
            raise RuntimeError("telegram down")
        self.calls.append(("video", chat_id, file_id, kwargs))

    async def send_document(self, chat_id, file_id, **kwargs):
        if self.fail:
            raise RuntimeError("telegram down")
        self.calls.append(("document", chat_id, file_id, kwargs))

    async def send_message(self, chat_id, text, **kwargs):
        self.messages.append(text)


def test_send_episode_video_uses_file_id():
    anime = Anime(id=1, slug="x", title="Show", year=2025, rating=8.0, episodes_total=2,
                  status="ongoing", genres=[])
    episode = Episode(id=5, anime_id=1, number=2, title="Second", storage="telegram",
                      telegram_file_id="FILE_ID", telegram_file_unique_id="U", telegram_media_kind="video",
                      telegram_duration=1400, telegram_width=1920, telegram_height=1080)

    bot = FakeBot()
    assert run(send_episode_video(bot, 111, episode, anime)) is True
    assert bot.calls[0][0] == "video"
    assert bot.calls[0][2] == "FILE_ID"
    assert "2-qism" in episode_caption(anime, episode)

    episode.telegram_media_kind = "document"
    bot2 = FakeBot()
    assert run(send_episode_video(bot2, 111, episode, anime)) is True
    assert bot2.calls[0][0] == "document"


def test_send_episode_video_handles_missing_and_errors():
    anime = Anime(id=1, slug="x", title="Show", year=2025, rating=8.0, episodes_total=1,
                  status="ongoing", genres=[])
    episode = Episode(id=6, anime_id=1, number=1, title="One", storage="telegram")

    bot = FakeBot()
    assert run(send_episode_video(bot, 1, episode, anime)) is False
    assert any("yuklanmagan" in m for m in bot.messages)

    episode.telegram_file_id = "FILE"
    failing = FakeBot(fail=True)
    assert run(send_episode_video(failing, 1, episode, anime)) is False
    assert any("Kutilmagan xatolik" in m for m in failing.messages)

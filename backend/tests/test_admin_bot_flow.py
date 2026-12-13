"""End-to-end test of the admin bot upload flow through the real dispatcher.

Telegram network calls are replaced by an in-memory session. The test proves the
handler stack, FSM, database writes and file_id playback work together.
"""
from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.base import BaseSession
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    Chat,
    Message,
    PhotoSize,
    Update,
    User as TgUser,
    Video,
)
from sqlalchemy import select

from app.bot import admin_flow, handlers, playback
from app.bot.middlewares import UserMiddleware
from app.models import Anime, Episode, UploadSession, User

ADMIN_TG = 910000333


class MockSession(BaseSession):
    def __init__(self) -> None:
        super().__init__()
        self.requests: list = []

    async def make_request(self, bot, method, timeout=None):
        self.requests.append(method)
        name = type(method).__name__
        if name in {"SendMessage", "SendVideo", "SendDocument", "EditMessageText",
                    "EditMessageReplyMarkup", "SendPhoto"}:
            return Message(
                message_id=len(self.requests),
                date=datetime.now(UTC),
                chat=Chat(id=ADMIN_TG, type="private"),
                text=getattr(method, "text", None),
            )
        return True

    async def stream_content(self, *args, **kwargs):
        yield b""

    async def close(self) -> None:
        return None

    def sent_texts(self) -> list[str]:
        names = {"SendMessage", "EditMessageText"}
        return [m.text for m in self.requests if type(m).__name__ in names and getattr(m, "text", None)]

    def sent_videos(self) -> list[str]:
        return [m.video for m in self.requests if type(m).__name__ == "SendVideo"]


def _update_message(counter: list[int], text: str | None = None, video: Video | None = None) -> Update:
    counter[0] += 1
    return Update(
        update_id=counter[0],
        message=Message(
            message_id=counter[0],
            date=datetime.now(UTC),
            chat=Chat(id=ADMIN_TG, type="private"),
            from_user=TgUser(id=ADMIN_TG, is_bot=False, first_name="Admin"),
            text=text,
            video=video,
        ),
    )


def _update_callback(counter: list[int], data: str) -> Update:
    counter[0] += 1
    return Update(
        update_id=counter[0],
        callback_query=CallbackQuery(
            id=uuid.uuid4().hex,
            from_user=TgUser(id=ADMIN_TG, is_bot=False, first_name="Admin"),
            chat_instance="test",
            data=data,
            message=Message(
                message_id=counter[0],
                date=datetime.now(UTC),
                chat=Chat(id=ADMIN_TG, type="private"),
                text="previous",
            ),
        ),
    )


def _video(number: int) -> Video:
    return Video(
        file_id=f"FILE_ID_INT_{number}",
        file_unique_id=f"UNIQ_INT_{number}",
        width=1280,
        height=720,
        duration=1440,
        file_name=f"episode-{number}.mp4",
        mime_type="video/mp4",
        file_size=10 * 1024 * 1024,
        thumbnail=PhotoSize(file_id="THUMB_INT", file_unique_id="THUMB_U", width=320, height=180),
    )


def test_admin_upload_flow_end_to_end(client):
    from app.db.session import SessionLocal

    async def prepare_admin():
        async with SessionLocal() as db:
            user = (await db.execute(select(User).where(User.telegram_id == ADMIN_TG))).scalar_one_or_none()
            if user is None:
                user = User(telegram_id=ADMIN_TG, first_name="Admin", is_admin=True,
                            referral_code=f"ADM{uuid.uuid4().hex[:5].upper()}")
                db.add(user)
                await db.commit()

    asyncio.run(prepare_admin())

    async def flow():
        session = MockSession()
        bot = Bot(token="42:TEST", session=session,
                  default=DefaultBotProperties(parse_mode=ParseMode.HTML))
        dp = Dispatcher(storage=MemoryStorage())
        dp.message.middleware(UserMiddleware())
        dp.callback_query.middleware(UserMiddleware())
        dp.include_router(admin_flow.router)
        dp.include_router(playback.router)
        dp.include_router(handlers.router)

        counter = [0]

        async def feed(update: Update):
            await dp.feed_update(bot, update)

        await feed(_update_message(counter, "/admin"))
        assert any("Admin panel" in t for t in session.sent_texts())

        await feed(_update_callback(counter, "adm:add"))
        await feed(_update_message(counter, "Integration Video Anime"))
        await feed(_update_message(counter, "/skip"))
        await feed(_update_message(counter, "/skip"))
        await feed(_update_message(counter, "2025"))
        await feed(_update_message(counter, "8.7"))
        await feed(_update_callback(counter, "af:status:ongoing"))
        await feed(_update_callback(counter, "af:gdone"))
        await feed(_update_callback(counter, "af:postskip"))
        assert any("yaratildi" in t for t in session.sent_texts())

        async with SessionLocal() as db:
            anime = (await db.execute(
                select(Anime).where(Anime.title == "Integration Video Anime")
            )).scalar_one()
            upload_session = (await db.execute(
                select(UploadSession).where(UploadSession.anime_id == anime.id)
            )).scalar_one()
            assert upload_session.status == "active"
            assert upload_session.next_number == 1
            anime_id = anime.id

        await feed(_update_message(counter, video=_video(1)))
        assert any("1-qism saqlandi" in t for t in session.sent_texts())

        async with SessionLocal() as db:
            episode = (await db.execute(
                select(Episode).where(Episode.anime_id == anime_id, Episode.number == 1)
            )).scalar_one()
            assert episode.telegram_file_id == "FILE_ID_INT_1"
            assert episode.storage == "telegram"
            assert episode.telegram_file_unique_id == "UNIQ_INT_1"
            assert episode.telegram_duration == 1440
            assert episode.uploaded_via == "bot"
            episode_id = episode.id
            session_row = (await db.execute(
                select(UploadSession).where(UploadSession.anime_id == anime_id)
            )).scalar_one()
            assert session_row.next_number == 2
            assert session_row.uploaded_count == 1
            session_id = session_row.id

        # Pause and resume the same upload process.
        await feed(_update_callback(counter, "up:cancel"))
        async with SessionLocal() as db:
            paused = await db.get(UploadSession, session_id)
            assert paused.status == "paused"

        await feed(_update_callback(counter, f"adm:resume:{session_id}"))
        await feed(_update_message(counter, video=_video(2)))
        async with SessionLocal() as db:
            episode2 = (await db.execute(
                select(Episode).where(Episode.anime_id == anime_id, Episode.number == 2)
            )).scalar_one()
            assert episode2.telegram_file_id == "FILE_ID_INT_2"

        await feed(_update_callback(counter, "up:finish"))
        assert any("Yuklash tugadi" in t for t in session.sent_texts())
        async with SessionLocal() as db:
            finished = await db.get(UploadSession, session_id)
            assert finished.status == "finished"

        # Playback: the bot sends the stored file_id.
        await feed(_update_callback(counter, f"epv:{episode_id}"))
        assert "FILE_ID_INT_1" in session.sent_videos()

        await bot.session.close()

    asyncio.run(flow())

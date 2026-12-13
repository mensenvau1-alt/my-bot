"""Bot and dispatcher construction (shared by webhook and polling)."""
from __future__ import annotations

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from app.bot import admin_flow, handlers, playback
from app.bot.middlewares import UserMiddleware
from app.core.config import settings

_bot: Bot | None = None
_dp: Dispatcher | None = None


def build() -> tuple[Bot, Dispatcher]:
    global _bot, _dp
    if _bot is not None and _dp is not None:
        return _bot, _dp
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN is required to start the bot")
    session = None
    if settings.telegram_local_api_url:
        # Local Bot API server: raises file limits up to 2000 MB.
        session = AiohttpSession(api=TelegramAPIServer.from_base(settings.telegram_local_api_url))
    _bot = Bot(settings.bot_token, session=session,
               default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    _dp = Dispatcher()
    _dp.message.middleware(UserMiddleware())
    _dp.callback_query.middleware(UserMiddleware())
    # Admin flow and playback must see commands/callbacks before the main router.
    _dp.include_router(admin_flow.router)
    _dp.include_router(playback.router)
    _dp.include_router(handlers.router)
    return _bot, _dp


def get_dispatcher() -> Dispatcher:
    return build()[1]


async def set_commands(bot: Bot) -> None:
    await bot.set_my_commands([
        BotCommand(command="start", description="Main menu"),
        BotCommand(command="app", description="Open the Mini App"),
        BotCommand(command="search", description="Search anime"),
        BotCommand(command="favorites", description="My favorites"),
        BotCommand(command="profile", description="My profile"),
        BotCommand(command="referral", description="Invite friends"),
        BotCommand(command="admin", description="Admin panel"),
        BotCommand(command="help", description="Help"),
    ])


async def start_polling() -> None:
    bot, dp = build()
    await set_commands(bot)
    await bot.delete_webhook(drop_pending_updates=False)
    await dp.start_polling(bot)

"""User loading, ban check and mandatory-subscription gate."""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject, User as TgUser
from sqlalchemy import select

from app.bot.keyboards import subscribe_keyboard
from app.core.config import settings
from app.i18n import normalize_language, t
from app.db.session import SessionLocal
from app.models import User
from app.services import referral as referral_service
from app.services import subscription as subscription_service
from app.services.settings import get_setting

FREE_CALLBACKS = {"check_sub", "noop", "menu", "help", "lang", "langset"}


async def get_or_create_user(session, tg_user: TgUser, start_param: str | None = None) -> User:
    user = (await session.execute(select(User).where(User.telegram_id == tg_user.id))).scalar_one_or_none()
    if user is None:
        user = User(
            telegram_id=tg_user.id,
            username=tg_user.username,
            first_name=tg_user.first_name or "Friend",
            last_name=tg_user.last_name,
            language_code=tg_user.language_code,
            referral_code=await referral_service.new_referral_code(session),
        )
        session.add(user)
    else:
        user.first_name = tg_user.first_name or user.first_name
        user.username = tg_user.username
    await session.commit()
    await session.refresh(user)
    if user.is_banned:
        return user
    if start_param and start_param.startswith("ref_"):
        referrer = (await session.execute(
            select(User).where(User.referral_code == start_param[4:])
        )).scalar_one_or_none()
        if referrer:
            await referral_service.apply_referral(session, user, referrer)
    return user


class UserMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")
        if tg_user is None or tg_user.is_bot:
            return await handler(event, data)

        start_param = None
        if isinstance(event, Message) and event.text and event.text.startswith("/start"):
            parts = event.text.split(maxsplit=1)
            start_param = parts[1].strip() if len(parts) > 1 else None

        async with SessionLocal() as session:
            user = await get_or_create_user(session, tg_user, start_param)
            lang = normalize_language(user.language)
            if user.is_banned:
                if isinstance(event, Message):
                    await event.answer(t(lang, "banned") + "\n" + (user.ban_reason or ""))
                elif isinstance(event, CallbackQuery):
                    await event.answer(t(lang, "banned_alert"), show_alert=True)
                return None

            action = ""
            if isinstance(event, CallbackQuery):
                action = event.data or ""
            elif isinstance(event, Message) and event.text:
                action = event.text.split()[0]

            is_admin_user = user.is_admin or tg_user.id in settings.superadmins
            auto_configured = await get_setting(session, "mandatory_subscription")
            if (auto_configured.get("enabled") and not is_admin_user
                    and action not in FREE_CALLBACKS | {"/start"}):
                if not user.is_verified:
                    enabled, subscribed, channels = await subscription_service.check_user(session, user.telegram_id)
                    if enabled and subscribed:
                        user.is_verified = True
                        await session.commit()
                    else:
                        text = t(lang, "sub_need")
                        if isinstance(event, Message):
                            await event.answer(text, reply_markup=subscribe_keyboard(channels, lang))
                        elif isinstance(event, CallbackQuery):
                            await event.message.answer(text, reply_markup=subscribe_keyboard(channels, lang))
                            await event.answer()
                        return None

            data["db_user"] = user
            data["db_session"] = session
            data["lang"] = lang
            return await handler(event, data)

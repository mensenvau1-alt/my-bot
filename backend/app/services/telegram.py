"""Thin Telegram Bot API client used by the API, scheduler and bot."""
from __future__ import annotations

from typing import Any

import httpx

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)
CLOUD_API_BASE = "https://api.telegram.org"


def api_base() -> str:
    """Base URL of the Bot API. A local Bot API server is optional and raises file limits."""
    return (settings.telegram_local_api_url or CLOUD_API_BASE).rstrip("/")


class TelegramError(RuntimeError):
    def __init__(self, method: str, description: str, code: int = 0):
        super().__init__(f"{method}: {description}")
        self.method = method
        self.description = description
        self.code = code


def is_configured() -> bool:
    return bool(settings.bot_token)


async def call(method: str, payload: dict[str, Any] | None = None, files: dict | None = None) -> Any:
    if not settings.bot_token:
        raise TelegramError(method, "BOT_TOKEN is not configured", 503)
    url = f"{api_base()}/bot{settings.bot_token}/{method}"
    async with httpx.AsyncClient(timeout=30) as client:
        if files:
            resp = await client.post(url, data=payload or {}, files=files)
        else:
            resp = await client.post(url, json=payload or {})
    try:
        data = resp.json()
    except ValueError:
        raise TelegramError(method, f"Bad response ({resp.status_code})", resp.status_code)
    if not data.get("ok"):
        raise TelegramError(method, data.get("description", "unknown error"), data.get("error_code", resp.status_code))
    return data.get("result")


async def send_message(chat_id: int | str, text: str, reply_markup: dict | None = None,
                       disable_preview: bool = True) -> dict:
    payload: dict[str, Any] = {"chat_id": chat_id, "text": text, "parse_mode": "HTML",
                               "disable_web_page_preview": disable_preview}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return await call("sendMessage", payload)


async def send_photo(chat_id: int | str, photo: str, caption: str | None = None,
                     reply_markup: dict | None = None) -> dict:
    payload: dict[str, Any] = {"chat_id": chat_id, "photo": photo, "parse_mode": "HTML"}
    if caption:
        payload["caption"] = caption[:1024]
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return await call("sendPhoto", payload)


async def send_video(chat_id: int | str, file_id: str, caption: str | None = None,
                     reply_markup: dict | None = None, duration: int | None = None,
                     width: int | None = None, height: int | None = None) -> dict:
    payload: dict[str, Any] = {"chat_id": chat_id, "video": file_id, "parse_mode": "HTML",
                               "supports_streaming": True}
    if caption:
        payload["caption"] = caption[:1024]
    if reply_markup:
        payload["reply_markup"] = reply_markup
    if duration:
        payload["duration"] = duration
    if width:
        payload["width"] = width
    if height:
        payload["height"] = height
    return await call("sendVideo", payload)


async def send_document(chat_id: int | str, file_id: str, caption: str | None = None,
                        reply_markup: dict | None = None) -> dict:
    payload: dict[str, Any] = {"chat_id": chat_id, "document": file_id, "parse_mode": "HTML"}
    if caption:
        payload["caption"] = caption[:1024]
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return await call("sendDocument", payload)


async def delete_message(chat_id: int | str, message_id: int) -> bool:
    try:
        await call("deleteMessage", {"chat_id": chat_id, "message_id": message_id})
        return True
    except TelegramError as exc:
        log.warning("deleteMessage failed: %s", exc)
        return False


async def get_chat_member(chat_id: int | str, user_id: int) -> dict:
    return await call("getChatMember", {"chat_id": chat_id, "user_id": user_id})


async def get_chat(chat_id: int | str) -> dict:
    return await call("getChat", {"chat_id": chat_id})


async def set_webhook() -> bool:
    if not settings.bot_token:
        return False
    url = f"{settings.backend_url}/api/bot/webhook/{settings.webhook_secret}"
    await call("setWebhook", {"url": url, "drop_pending_updates": False,
                              "allowed_updates": ["message", "callback_query", "chat_member"]})
    log.info("Webhook set to %s", url)
    return True


async def set_menu_button() -> bool:
    """Open the Mini App from the chat menu button (no BotFather step needed)."""
    if not settings.bot_token or not settings.miniapp_is_public:
        return False
    await call("setChatMenuButton", {
        "menu_button": {
            "type": "web_app",
            "text": settings.app_name,
            "web_app": {"url": settings.miniapp_url.rstrip("/")},
        }
    })
    log.info("Menu button set to %s", settings.miniapp_url)
    return True


async def delete_webhook() -> bool:
    await call("deleteWebhook", {"drop_pending_updates": False})
    return True


async def get_me() -> dict:
    return await call("getMe")


async def create_invite_link(chat_id: int | str) -> str:
    result = await call("createChatInviteLink", {"chat_id": chat_id})
    return result.get("invite_link", "")


SUBSCRIBED_STATUSES = {"member", "administrator", "creator"}


async def is_subscribed(chat_id: int | str, user_id: int) -> bool | None:
    """True/False, or None when the check could not run (bot not configured / no rights)."""
    try:
        member = await get_chat_member(chat_id, user_id)
    except TelegramError as exc:
        log.warning("Membership check failed for %s in %s: %s", user_id, chat_id, exc)
        return None
    return member.get("status") in SUBSCRIBED_STATUSES

"""Telegram webhook endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException, Request, status
from aiogram.types import Update

from app.core.config import settings
from app.core.logging import get_logger
from app.services import telegram

router = APIRouter(prefix="/api/bot", tags=["bot"])
log = get_logger(__name__)


@router.post("/webhook/{secret}")
async def telegram_webhook(secret: str, request: Request,
                           x_telegram_bot_api_secret_token: str | None = Header(default=None)):
    if secret != settings.webhook_secret:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Bad webhook secret")
    if not settings.bot_token:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Bot token is not configured")

    payload = await request.json()
    from app.bot.runner import get_dispatcher

    dispatcher = get_dispatcher()
    update = Update.model_validate(payload)
    try:
        await dispatcher.feed_update(dispatcher.bot, update)
    except Exception:  # noqa: BLE001 - never return 500 to Telegram
        log.exception("Webhook update failed")
    return {"ok": True}


@router.get("/info")
async def bot_info():
    configured = telegram.is_configured()
    info = None
    if configured:
        try:
            me = await telegram.call("getMe")
            info = {"id": me.get("id"), "username": me.get("username"), "name": me.get("first_name")}
        except telegram.TelegramError as exc:
            info = {"error": str(exc)}
    return {"configured": configured, "bot": info, "webhook_path": f"/api/bot/webhook/{settings.webhook_secret}"[:22] + "..."}


@router.post("/setup")
async def setup_bot():
    if not telegram.is_configured():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "BOT_TOKEN is not configured")
    try:
        await telegram.set_webhook()
    except telegram.TelegramError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    return {"ok": True, "webhook": f"{settings.backend_url}/api/bot/webhook/{settings.webhook_secret}"}

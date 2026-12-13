"""Extract Telegram video metadata and user-facing errors for the upload flow."""
from __future__ import annotations

from aiogram.types import Message

from app.core.config import settings
from app.services.episodes import TelegramMedia, human_size

VIDEO_EXTENSIONS = (".mp4", ".mkv", ".webm", ".avi", ".mov", ".m4v", ".mpeg", ".mpg")


def _size_error(size: int | None) -> str:
    limit = settings.video_limit_mb
    where = "local Bot API server" if settings.telegram_local_api_url else "cloud Bot API"
    return (
        "⚠️ <b>Video hajmi juda katta.</b>\n\n"
        f"Fayl: <b>{human_size(size)}</b>\n"
        f"Ruxsat etilgan chegara: <b>{limit} MB</b> ({where}).\n\n"
        "Kattaroq fayllar uchun Local Bot API Server ulang yoki videoni siqib qayta yuboring."
    )


def extract_media(message: Message) -> tuple[TelegramMedia | None, str | None]:
    """Return (media, error). Only one of them is set. No file is downloaded."""
    if message.video:
        video = message.video
        if video.file_size and video.file_size > settings.video_limit_mb * 1024 * 1024:
            return None, _size_error(video.file_size)
        thumb = video.thumbnail.file_id if video.thumbnail else None
        return TelegramMedia(
            file_id=video.file_id,
            file_unique_id=video.file_unique_id,
            media_kind="video",
            file_name=video.file_name,
            mime_type=video.mime_type,
            file_size=video.file_size,
            duration=video.duration or 0,
            width=video.width,
            height=video.height,
            thumbnail_file_id=thumb,
        ), None

    if message.document:
        document = message.document
        name = (document.file_name or "").lower()
        mime = document.mime_type or ""
        is_video_file = mime.startswith("video/") or name.endswith(VIDEO_EXTENSIONS)
        if not is_video_file:
            return None, (
                "⚠️ <b>Bu fayl video emas.</b>\n\n"
                "Faqat video fayl yuboring (mp4, mkv, webm) yoki videoni “Video” sifatida yuboring."
            )
        if document.file_size and document.file_size > settings.video_limit_mb * 1024 * 1024:
            return None, _size_error(document.file_size)
        return TelegramMedia(
            file_id=document.file_id,
            file_unique_id=document.file_unique_id,
            media_kind="document",
            file_name=document.file_name,
            mime_type=document.mime_type,
            file_size=document.file_size,
            duration=0,
        ), None

    if message.animation:
        return None, (
            "⚠️ <b>Animatsiya (GIF) qabul qilinmaydi.</b>\n\n"
            "Iltimos, videoni oddiy video sifatida yuboring."
        )

    if message.forward_origin:
        return None, (
            "⚠️ <b>Videoni olish imkoni bo'lmadi.</b>\n\n"
            "Bu xabar himoyalangan kontentdan forward qilingan yoki forward qilish taqiqlangan.\n"
            "Videoni kanaldan yuklab, botga <b>to'g'ridan-to'g'ri</b> yuboring."
        )

    return None, (
        "⚠️ <b>Video topilmadi.</b>\n\n"
        "Menga video xabar yuboring yoki boshqa kanaldan videoni forward qiling.\n"
        "Boshqa turdagi fayl (rasm, audio, matn) qabul qilinmaydi."
    )

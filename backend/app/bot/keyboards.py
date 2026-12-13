"""Inline keyboards for the Telegram bot (all labels translated)."""
from __future__ import annotations

from urllib.parse import quote

from app.core.config import settings
from app.i18n import LANGUAGE_LABELS, t


def has_public_miniapp() -> bool:
    """Telegram rejects localhost and plain HTTP URLs in inline buttons."""
    host = settings.miniapp_url.strip().lower()
    if not host.startswith("https://"):
        return False
    return not any(part in host for part in ("localhost", "127.0.0.1", "0.0.0.0"))


def miniapp_url(anime_slug: str | None = None) -> str:
    base = settings.miniapp_url.rstrip("/")
    return f"{base}?anime={quote(anime_slug)}" if anime_slug else base


def main_menu(lang: str | None = None, is_admin: bool = False) -> dict:
    rows = [
        [{"text": t(lang, "btn_search"), "callback_data": "search"}],
        [
            {"text": t(lang, "btn_catalog"), "callback_data": "catalog:0"},
            {"text": t(lang, "btn_genres"), "callback_data": "genres"},
        ],
        [
            {"text": t(lang, "btn_years"), "callback_data": "years"},
            {"text": t(lang, "btn_categories"), "callback_data": "categories"},
        ],
        [
            {"text": t(lang, "btn_favorites"), "callback_data": "favs:0"},
            {"text": t(lang, "btn_recent"), "callback_data": "recent"},
        ],
        [
            {"text": t(lang, "btn_profile"), "callback_data": "profile"},
            {"text": t(lang, "btn_referral"), "callback_data": "referral"},
        ],
        [
            {"text": t(lang, "btn_notifications"), "callback_data": "notifications"},
            {"text": t(lang, "btn_language"), "callback_data": "lang"},
        ],
    ]
    if has_public_miniapp():
        rows.append([{"text": t(lang, "btn_open_app", app=settings.app_name), "url": miniapp_url()}])
    if is_admin:
        rows.insert(0, [{"text": t(lang, "btn_admin"), "callback_data": "adm:menu"}])
    return {"inline_keyboard": rows}


def back_menu(lang: str | None = None) -> dict:
    return {"inline_keyboard": [[{"text": t(lang, "btn_main_menu"), "callback_data": "menu"}]]}


def language_keyboard(current: str | None = None, prefix: str = "lang") -> dict:
    """Language chooser. ``prefix=lang`` saves the language; ``prefix=langset`` keeps the menu."""
    rows = [
        [{"text": f"{'✅ ' if code == current else ''}{label}", "callback_data": f"{prefix}:{code}"}]
        for code, label in LANGUAGE_LABELS.items()
    ]
    return {"inline_keyboard": rows}


def subscribe_keyboard(channels: list[dict], lang: str | None = None) -> dict:
    rows = []
    for ch in channels:
        label = ch.get("title") or "Channel"
        if ch.get("invite_link"):
            rows.append([{"text": t(lang, "btn_subscribe", title=label), "url": ch["invite_link"]}])
    rows.append([{"text": t(lang, "btn_check_sub"), "callback_data": "check_sub"}])
    return {"inline_keyboard": rows}


def anime_keyboard(anime_id: int, is_favorite: bool, page: int = 0, slug: str | None = None,
                   share_text: str = "", episodes_count: int = 0, lang: str | None = None) -> dict:
    fav_text = t(lang, "btn_remove_fav" if is_favorite else "btn_add_fav")
    public = has_public_miniapp()
    share_target = miniapp_url(slug) if public else f"https://t.me/{settings.bot_username}"
    share_url = f"https://t.me/share/url?url={quote(share_target)}&text={quote(share_text)}"
    rows = []
    if episodes_count:
        rows.append([{"text": t(lang, "btn_episodes", count=episodes_count),
                      "callback_data": f"eps:{anime_id}:0"}])
    if public:
        rows.append([{"text": t(lang, "btn_watch_app"), "url": miniapp_url(slug)}])
    rows += [
        [{"text": fav_text, "callback_data": f"fav:{anime_id}:{page}"}],
        [{"text": t(lang, "btn_share"), "url": share_url}],
        [{"text": t(lang, "btn_back_catalog"), "callback_data": f"catalog:{page}"}],
    ]
    return {"inline_keyboard": rows}


def list_keyboard(items: list[tuple[str, str]], page: int, pages: int, prefix: str,
                  lang: str | None = None, extra: list[list[dict]] | None = None) -> dict:
    rows = [[{"text": title, "callback_data": data}] for title, data in items]
    nav = []
    if page > 0:
        nav.append({"text": t(lang, "btn_prev"), "callback_data": f"{prefix}:{page - 1}"})
    nav.append({"text": f"{page + 1}/{max(pages, 1)}", "callback_data": "noop"})
    if page + 1 < pages:
        nav.append({"text": t(lang, "btn_next"), "callback_data": f"{prefix}:{page + 1}"})
    if nav:
        rows.append(nav)
    if extra:
        rows.extend(extra)
    rows.append([{"text": t(lang, "btn_main_menu"), "callback_data": "menu"}])
    return {"inline_keyboard": rows}

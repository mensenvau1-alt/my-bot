"""Keyboards for the admin upload flow in the Telegram bot."""
from __future__ import annotations

from app.bot.keyboards import has_public_miniapp, miniapp_url


def admin_menu() -> dict:
    return {
        "inline_keyboard": [
            [{"text": "➕ Anime qo'shish", "callback_data": "adm:add"}],
            [{"text": "🎞 Qismlarni yuklash", "callback_data": "adm:episodes"}],
            [
                {"text": "📚 Anime ro'yxati", "callback_data": "adm:list"},
                {"text": "📊 Statistika", "callback_data": "adm:stats"},
            ],
            [{"text": "⏸ Yuklash jarayonlari", "callback_data": "adm:sessions"}],
            [{"text": "🏠 Main menu", "callback_data": "menu"}],
        ]
    }


def cancel_only() -> dict:
    return {"inline_keyboard": [[{"text": "❌ Bekor qilish", "callback_data": "up:cancel"}]]}


def status_choices() -> dict:
    return {
        "inline_keyboard": [
            [{"text": "🟢 Ongoing", "callback_data": "af:status:ongoing"}],
            [{"text": "🔵 Completed", "callback_data": "af:status:completed"}],
            [{"text": "🟠 Upcoming", "callback_data": "af:status:upcoming"}],
            [{"text": "❌ Bekor qilish", "callback_data": "up:cancel"}],
        ]
    }


def genres_choices(genres: list, selected: set[int]) -> dict:
    rows: list[list[dict]] = []
    row: list[dict] = []
    for genre in genres:
        mark = "✅ " if genre.id in selected else ""
        row.append({"text": f"{mark}{genre.emoji or '🎭'} {genre.name}", "callback_data": f"af:g:{genre.id}"})
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([{"text": "➡️ Davom etish", "callback_data": "af:gdone"}])
    rows.append([{"text": "❌ Bekor qilish", "callback_data": "up:cancel"}])
    return {"inline_keyboard": rows}


def poster_step() -> dict:
    return {
        "inline_keyboard": [
            [{"text": "⏭ Poster yo'q", "callback_data": "af:postskip"}],
            [{"text": "❌ Bekor qilish", "callback_data": "up:cancel"}],
        ]
    }


def after_episode_saved(anime_id: int, has_next: bool = True) -> dict:
    rows = []
    if has_next:
        rows.append([{"text": "➕ Yana qism qo'shish", "callback_data": "up:more"}])
    rows.append([
        {"text": "🔢 Raqamni o'zgartirish", "callback_data": "up:number"},
        {"text": "✅ Yuklashni tugatish", "callback_data": "up:finish"},
    ])
    rows.append([{"text": "❌ Bekor qilish (keyin davom etish mumkin)", "callback_data": "up:cancel"}])
    if has_public_miniapp():
        rows.append([{"text": "🌐 Mini Appda ko'rish", "url": miniapp_url()}])
    return {"inline_keyboard": rows}


def anime_picker(anime_list: list, prefix: str = "adm:pick") -> dict:
    rows = [[{"text": f"{a.title[:40]} ({a.episodes_total} ep)", "callback_data": f"{prefix}:{a.id}"}] for a in anime_list]
    rows.append([{"text": "🏠 Admin panel", "callback_data": "adm:menu"}])
    return {"inline_keyboard": rows}


def sessions_list(sessions: list) -> dict:
    rows = [
        [{"text": f"▶️ {item['title'][:35]} — {item['uploaded']} qism", "callback_data": f"adm:resume:{item['id']}"}]
        for item in sessions
    ]
    rows.append([{"text": "🏠 Admin panel", "callback_data": "adm:menu"}])
    return {"inline_keyboard": rows}


def episode_list(anime_id: int, episodes: list, page: int, pages: int) -> dict:
    rows = [[{"text": f"▶️ {e.number}. {e.title[:38]}", "callback_data": f"epv:{e.id}"}] for e in episodes]
    nav = []
    if page > 0:
        nav.append({"text": "◀️", "callback_data": f"eps:{anime_id}:{page - 1}"})
    nav.append({"text": f"{page + 1}/{max(pages, 1)}", "callback_data": "noop"})
    if page + 1 < pages:
        nav.append({"text": "▶️", "callback_data": f"eps:{anime_id}:{page + 1}"})
    if nav:
        rows.append(nav)
    rows.append([{"text": "⬅️ Anime", "callback_data": f"anime:{anime_id}:0"}])
    return {"inline_keyboard": rows}

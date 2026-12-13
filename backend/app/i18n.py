"""Translation layer for the Telegram bot and notifications.

Interface languages: Uzbek (default), Russian, English.
Dubbing/audio language of an anime is a separate concept (see ``app.i18n.dubbing``).
"""
from __future__ import annotations

from typing import Any

DEFAULT_LANGUAGE = "uz"
SUPPORTED_LANGUAGES: tuple[str, ...] = ("uz", "ru", "en")
LANGUAGE_LABELS: dict[str, str] = {"uz": "🇺🇿 O'zbekcha", "ru": "🇷🇺 Русский", "en": "🇬🇧 English"}

# Dubbing / audio languages available for an anime title.
DUBBING_LANGUAGES: tuple[str, ...] = ("uz", "ru", "ja", "en")
DUBBING_LABELS: dict[str, str] = {
    "uz": "🇺🇿 Uzbek",
    "ru": "🇷🇺 Russian",
    "ja": "🇯🇵 Japanese",
    "en": "🇬🇧 English",
}


def normalize_language(code: str | None) -> str:
    """Map arbitrary input (``ru-RU``, ``UZ``, Telegram locale) to a supported code."""
    if not code:
        return DEFAULT_LANGUAGE
    base = str(code).strip().lower().replace("_", "-").split("-")[0]
    return base if base in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE


def normalize_dubbing(code: str | None) -> str | None:
    if not code:
        return None
    base = str(code).strip().lower().replace("_", "-").split("-")[0]
    return base if base in DUBBING_LANGUAGES else None


TEXTS: dict[str, dict[str, str]] = {
    # ---------------------------------------------------------------- labels
    "uz": {
        "status_ongoing": "Davom etmoqda",
        "status_completed": "Yakunlangan",
        "status_upcoming": "Tez kunda",
        "lbl_rating": "Reyting",
        "lbl_year": "Yil",
        "lbl_genres": "Janrlar",
        "lbl_episodes": "Qismlar",
        "lbl_status": "Holat",
        "lbl_dubbing": "Ovoz",
        "lbl_audio": "Asl tili",
        "ep_short": "qism",
        "btn_search": "🔎 Anime qidirish",
        "btn_catalog": "🗂 Katalog",
        "btn_genres": "🎭 Janrlar",
        "btn_years": "📅 Yil bo'yicha",
        "btn_categories": "🏷 Toifa",
        "btn_favorites": "⭐ Sevimlilar",
        "btn_recent": "🕘 Oxirgi ko'rilgan",
        "btn_profile": "👤 Profil",
        "btn_referral": "🎁 Do'stlarni taklif qilish",
        "btn_notifications": "🔔 Bildirishnomalar",
        "btn_open_app": "🌐 {app} ilovasini ochish",
        "btn_open_app_short": "🌐 Ilovani ochish",
        "btn_admin": "🛠 Admin panel",
        "btn_main_menu": "🏠 Asosiy menyu",
        "btn_language": "🌐 Til",
        "btn_settings": "⚙️ Sozlamalar",
        "btn_prev": "◀️ Oldingi",
        "btn_next": "Keyingi ▶️",
        "btn_check_sub": "✅ Obunani tekshirish",
        "btn_subscribe": "➕ {title} kanaliga obuna",
        "btn_add_fav": "⭐ Sevimlilarga qo'shish",
        "btn_remove_fav": "💔 Sevimlilardan olib tashlash",
        "btn_episodes": "📺 Qismlar ({count})",
        "btn_watch_app": "▶️ Ilovada ko'rish",
        "btn_share": "📤 Ulashish",
        "btn_back_catalog": "◀️ Katalog",
        "btn_share_invite": "📤 Havolani ulashish",
        "btn_anime": "⬅️ Anime",
        "btn_back": "🏠 Asosiy menyu",
        "welcome_hello": "👋 <b>{app}ga xush kelibsiz, {name}!</b>",
        "welcome_lead": "🎬 Anime olami shu yerda:",
        "welcome_b1": "• Tanlangan katalogni ko'ring",
        "welcome_b2": "• Nom, janr, yil yoki toifa bo'yicha qidiring",
        "welcome_b3": "• Sevimlilarni saqlang va tomoshani davom ettiring",
        "welcome_b4": "• Do'stlarni taklif qiling va ball yig'ing",
        "welcome_pick": "Quyidan variantni tanlang 👇",
        "enjoy": "🍿 Yoqimli tomosha! Boshqa animelar uchun menyu:",
        "sub_locked": "🔒 <b>Yana bir qadam</b>\n\nBotni ochish uchun kanallarimizga obuna bo'ling.",
        "sub_need": "🔒 Botdan foydalanish uchun kanallarimizga obuna bo'ling.",
        "help_text": (
            "ℹ️ <b>Buyruqlar</b>\n\n"
            "/start — asosiy menyu\n"
            "/app — Mini Appni ochish\n"
            "/search — anime qidirish\n"
            "/favorites — sevimlilar\n"
            "/profile — profil\n"
            "/referral — do'stlarni taklif qilish\n"
            "/language — tilni almashtirish\n"
            "/admin — admin panel (faqat adminlar)\n"
            "/cancel — joriy yuklashni bekor qilish\n"
            "/help — shu xabar"
        ),
        "help_short": "ℹ️ Animelarni ko'rish uchun tugmalardan foydalaning. Buyruqlar ro'yxati: /help.",
        "app_open": "🌐 {app} ilovasining to'liq versiyasini oching:",
        "open_mini_app": "Mini Appni ochish",
        "app_unavailable": "🌐 Mini App manzili hali sozlanmagan. Administrator uni ulagach, shu yerda ochiladi.",
        "search_prompt": "🔎 Qidirayotgan anime nomini yuboring.",
        "search_min": "Kamida 2 ta belgi yuboring 🙂",
        "search_none": "<b>{query}</b> bo'yicha anime topilmadi. Boshqa nomni sinab ko'ring.",
        "search_results": "“{query}” bo'yicha natijalar",
        "nothing_found": "Bu yerda hozircha hech narsa yo'q.",
        "catalog_title": "🗂 Katalog — {total} ta anime",
        "genre_not_found": "Janr topilmadi",
        "anime_year": "📅 {year} yil animelari",
        "status_anime": "🏷 {status} animelar",
        "choose_genre": "🎭 <b>Janrni tanlang</b>",
        "choose_year": "📅 <b>Chiqish yilini tanlang</b>",
        "choose_category": "🏷 <b>Toifani tanlang</b>",
        "anime_not_found": "Anime topilmadi",
        "watch_share": "{title} — {app}da tomosha qiling",
        "fav_added": "Sevimlilarga qo'shildi ⭐",
        "fav_removed": "Sevimlilardan olib tashlandi",
        "favs_title": "⭐ Sevimlilaringiz ({count})",
        "recent_title": "🕘 <b>Oxirgi ko'rilgan</b>",
        "recent_empty": "Hozircha bo'sh — avval anime oching.",
        "profile_points": "🏅 Ballar:",
        "profile_rank": "🏆 Reytingdagi o'rin:",
        "profile_favorites": "⭐ Sevimlilar:",
        "profile_viewed": "🕘 Ko'rilgan:",
        "profile_invited": "🎁 Taklif qilingan do'stlar:",
        "profile_joined": "📅 Qo'shilgan:",
        "ref_title": "🎁 <b>Do'stlarni taklif qiling, ball yig'ing</b>",
        "ref_body": "Shaxsiy havolangizni ulashing. Har bir qo'shilgan do'st uchun <b>{points} ball</b> olasiz.",
        "ref_invited": "👥 Taklif qilingan:",
        "ref_points": "🏅 Sizning ballaringiz:",
        "ref_share_text": "{app}ga men bilan qo'shiling",
        "notif_title": "🔔 <b>Bildirishnomalar</b>",
        "notif_empty": "Hozircha bildirishnoma yo'q.",
        "verified": "Tasdiqlandi ✅",
        "sub_confirmed": "✅ Obuna tasdiqlandi. Xush kelibsiz!",
        "sub_still": "Barcha kanallarga obuna bo'lishingiz kerak",
        "unknown_command": "Noma'lum buyruq. Imkoniyatlar uchun /help dan foydalaning.",
        "banned": "🚫 Hisobingiz cheklangan.",
        "banned_alert": "Hisobingiz cheklangan.",
        "lang_choose": "🌐 <b>Tilni tanlang</b>\n\nIlova, bot va bildirishnomalar shu tilda ishlaydi.",
        "lang_saved": "Til saqlandi ✅",
        "lang_title": "🌐 <b>Til</b>",
        "settings_title": "⚙️ <b>Sozlamalar</b>",
        "ep_n": "📺 <b>{number}-qism</b> — {title}",
        "ep_minutes": "⏱ {minutes} daqiqa",
        "ep_open_app": "🌐 Mini Appda ochish",
        "ep_share": "📤 Do'stga ulashish",
        "ep_missing": "⚠️ Bu qism uchun video hali yuklanmagan.",
        "ep_failed_title": "⚠️ <b>Videoni yuborib bo'lmadi.</b>",
        "ep_failed_body": "Fayl Telegramdan o'chirilgan, himoyalangan yoki botga ruxsat yo'q.\nAdministratorga xabar bering.",
        "ep_error": "⚠️ Kutilmagan xatolik. Keyinroq qayta urinib ko'ring.",
        "ep_not_found": "⚠️ Qism topilmadi.",
        "ep_sending": "Video yuborilmoqda…",
        "eps_title": "📺 <b>{title}</b> — qismlar",
        "eps_hint": "Tanlang, video Telegramda yuboriladi.",
        "eps_empty": "Hozircha qismlar yo'q.",
        "admin_panel": "🛠 <b>Admin panel</b>\n\nAnime qo'shing yoki mavjud animega qism yuklang.",
    },
    # ---------------------------------------------------------------- russian
    "ru": {
        "status_ongoing": "Выходит",
        "status_completed": "Завершён",
        "status_upcoming": "Скоро",
        "lbl_rating": "Рейтинг",
        "lbl_year": "Год",
        "lbl_genres": "Жанры",
        "lbl_episodes": "Серии",
        "lbl_status": "Статус",
        "lbl_dubbing": "Озвучка",
        "lbl_audio": "Оригинал",
        "ep_short": "сер.",
        "btn_search": "🔎 Поиск аниме",
        "btn_catalog": "🗂 Каталог",
        "btn_genres": "🎭 Жанры",
        "btn_years": "📅 По годам",
        "btn_categories": "🏷 Категория",
        "btn_favorites": "⭐ Избранное",
        "btn_recent": "🕘 Недавно смотрели",
        "btn_profile": "👤 Профиль",
        "btn_referral": "🎁 Пригласить друзей",
        "btn_notifications": "🔔 Уведомления",
        "btn_open_app": "🌐 Открыть приложение {app}",
        "btn_open_app_short": "🌐 Открыть приложение",
        "btn_admin": "🛠 Админ-панель",
        "btn_main_menu": "🏠 Главное меню",
        "btn_language": "🌐 Язык",
        "btn_settings": "⚙️ Настройки",
        "btn_prev": "◀️ Назад",
        "btn_next": "Вперёд ▶️",
        "btn_check_sub": "✅ Проверить подписку",
        "btn_subscribe": "➕ Подписаться на {title}",
        "btn_add_fav": "⭐ В избранное",
        "btn_remove_fav": "💔 Убрать из избранного",
        "btn_episodes": "📺 Серии ({count})",
        "btn_watch_app": "▶️ Смотреть в приложении",
        "btn_share": "📤 Поделиться",
        "btn_back_catalog": "◀️ Каталог",
        "btn_share_invite": "📤 Поделиться ссылкой",
        "btn_anime": "⬅️ Аниме",
        "btn_back": "🏠 Главное меню",
        "welcome_hello": "👋 <b>Добро пожаловать в {app}, {name}!</b>",
        "welcome_lead": "🎬 Мир аниме здесь:",
        "welcome_b1": "• Смотрите подборку каталога",
        "welcome_b2": "• Ищите по названию, жанру, году или категории",
        "welcome_b3": "• Сохраняйте избранное и продолжайте просмотр",
        "welcome_b4": "• Приглашайте друзей и получайте баллы",
        "welcome_pick": "Выберите вариант ниже 👇",
        "enjoy": "🍿 Приятного просмотра! Меню для других аниме:",
        "sub_locked": "🔒 <b>Ещё один шаг</b>\n\nПодпишитесь на наши каналы, чтобы открыть бота.",
        "sub_need": "🔒 Подпишитесь на наши каналы, чтобы пользоваться ботом.",
        "help_text": (
            "ℹ️ <b>Команды</b>\n\n"
            "/start — главное меню\n"
            "/app — открыть Mini App\n"
            "/search — поиск аниме\n"
            "/favorites — избранное\n"
            "/profile — профиль\n"
            "/referral — пригласить друзей\n"
            "/language — сменить язык\n"
            "/admin — админ-панель (только админы)\n"
            "/cancel — отменить загрузку\n"
            "/help — это сообщение"
        ),
        "help_short": "ℹ️ Используйте кнопки для просмотра аниме. Список команд: /help.",
        "app_open": "🌐 Откройте полную версию {app}:",
        "open_mini_app": "Открыть Mini App",
        "app_unavailable": "🌐 Адрес Mini App ещё не настроен. Он появится здесь после настройки администратором.",
        "search_prompt": "🔎 Отправьте название аниме, которое ищете.",
        "search_min": "Нужно минимум 2 символа 🙂",
        "search_none": "Аниме по запросу <b>{query}</b> не найдено. Попробуйте другое название.",
        "search_results": "Результаты по запросу «{query}»",
        "nothing_found": "Здесь пока ничего нет.",
        "catalog_title": "🗂 Каталог — {total} тайтлов",
        "genre_not_found": "Жанр не найден",
        "anime_year": "📅 Аниме {year} года",
        "status_anime": "🏷 Аниме: {status}",
        "choose_genre": "🎭 <b>Выберите жанр</b>",
        "choose_year": "📅 <b>Выберите год выхода</b>",
        "choose_category": "🏷 <b>Выберите категорию</b>",
        "anime_not_found": "Аниме не найдено",
        "watch_share": "Смотрите {title} в {app}",
        "fav_added": "Добавлено в избранное ⭐",
        "fav_removed": "Удалено из избранного",
        "favs_title": "⭐ Ваше избранное ({count})",
        "recent_title": "🕘 <b>Недавно смотрели</b>",
        "recent_empty": "Пока пусто — откройте любое аниме.",
        "profile_points": "🏅 Баллы:",
        "profile_rank": "🏆 Место в рейтинге:",
        "profile_favorites": "⭐ Избранное:",
        "profile_viewed": "🕘 Просмотрено:",
        "profile_invited": "🎁 Приглашено друзей:",
        "profile_joined": "📅 Регистрация:",
        "ref_title": "🎁 <b>Приглашайте друзей и получайте баллы</b>",
        "ref_body": "Поделитесь личной ссылкой. Вы получаете <b>{points} баллов</b> за каждого друга.",
        "ref_invited": "👥 Приглашено:",
        "ref_points": "🏅 Ваши баллы:",
        "ref_share_text": "Присоединяйтесь ко мне в {app}",
        "notif_title": "🔔 <b>Уведомления</b>",
        "notif_empty": "У вас пока нет уведомлений.",
        "verified": "Подтверждено ✅",
        "sub_confirmed": "✅ Подписка подтверждена. Добро пожаловать!",
        "sub_still": "Нужно подписаться на все каналы",
        "unknown_command": "Неизвестная команда. Список возможностей: /help.",
        "banned": "🚫 Ваш аккаунт ограничен.",
        "banned_alert": "Ваш аккаунт ограничен.",
        "lang_choose": "🌐 <b>Выберите язык</b>\n\nПриложение, бот и уведомления будут на этом языке.",
        "lang_saved": "Язык сохранён ✅",
        "lang_title": "🌐 <b>Язык</b>",
        "settings_title": "⚙️ <b>Настройки</b>",
        "ep_n": "📺 <b>Серия {number}</b> — {title}",
        "ep_minutes": "⏱ {minutes} мин",
        "ep_open_app": "🌐 Открыть в Mini App",
        "ep_share": "📤 Поделиться с другом",
        "ep_missing": "⚠️ Видео для этой серии ещё не загружено.",
        "ep_failed_title": "⚠️ <b>Не удалось отправить видео.</b>",
        "ep_failed_body": "Файл удалён, защищён или у бота нет доступа.\nСообщите администратору.",
        "ep_error": "⚠️ Неожиданная ошибка. Попробуйте позже.",
        "ep_not_found": "⚠️ Серия не найдена.",
        "ep_sending": "Видео отправляется…",
        "eps_title": "📺 <b>{title}</b> — серии",
        "eps_hint": "Выберите серию, видео придёт в Telegram.",
        "eps_empty": "Серий пока нет.",
        "admin_panel": "🛠 <b>Админ-панель</b>\n\nДобавьте аниме или загрузите серии.",
    },
    # ---------------------------------------------------------------- english
    "en": {
        "status_ongoing": "Ongoing",
        "status_completed": "Completed",
        "status_upcoming": "Upcoming",
        "lbl_rating": "Rating",
        "lbl_year": "Year",
        "lbl_genres": "Genres",
        "lbl_episodes": "Episodes",
        "lbl_status": "Status",
        "lbl_dubbing": "Dubbing",
        "lbl_audio": "Original audio",
        "ep_short": "ep",
        "btn_search": "🔎 Search anime",
        "btn_catalog": "🗂 Catalog",
        "btn_genres": "🎭 Genres",
        "btn_years": "📅 By year",
        "btn_categories": "🏷 Category",
        "btn_favorites": "⭐ Favorites",
        "btn_recent": "🕘 Recently viewed",
        "btn_profile": "👤 Profile",
        "btn_referral": "🎁 Invite friends",
        "btn_notifications": "🔔 Notifications",
        "btn_open_app": "🌐 Open {app} app",
        "btn_open_app_short": "🌐 Open app",
        "btn_admin": "🛠 Admin panel",
        "btn_main_menu": "🏠 Main menu",
        "btn_language": "🌐 Language",
        "btn_settings": "⚙️ Settings",
        "btn_prev": "◀️ Prev",
        "btn_next": "Next ▶️",
        "btn_check_sub": "✅ Check subscription",
        "btn_subscribe": "➕ Subscribe to {title}",
        "btn_add_fav": "⭐ Add to favorites",
        "btn_remove_fav": "💔 Remove from favorites",
        "btn_episodes": "📺 Episodes ({count})",
        "btn_watch_app": "▶️ Watch in app",
        "btn_share": "📤 Share",
        "btn_back_catalog": "◀️ Catalog",
        "btn_share_invite": "📤 Share invite link",
        "btn_anime": "⬅️ Anime",
        "btn_back": "🏠 Main menu",
        "welcome_hello": "👋 <b>Welcome to {app}, {name}!</b>",
        "welcome_lead": "🎬 Your anime world is here:",
        "welcome_b1": "• Browse a curated catalog",
        "welcome_b2": "• Search by name, genre, year or category",
        "welcome_b3": "• Save favorites and continue where you left off",
        "welcome_b4": "• Invite friends and collect points",
        "welcome_pick": "Pick an option below 👇",
        "enjoy": "🍿 Enjoy! Menu for more anime:",
        "sub_locked": "🔒 <b>One more step</b>\n\nSubscribe to our channels to unlock the bot.",
        "sub_need": "🔒 Please subscribe to our channels to use the bot.",
        "help_text": (
            "ℹ️ <b>Commands</b>\n\n"
            "/start — main menu\n"
            "/app — open the Mini App\n"
            "/search — search anime\n"
            "/favorites — your favorites\n"
            "/profile — your profile\n"
            "/referral — invite friends\n"
            "/language — change language\n"
            "/admin — admin panel (admins only)\n"
            "/cancel — cancel the current upload\n"
            "/help — this message"
        ),
        "help_short": "ℹ️ Use the buttons to browse anime. Open /help for the command list.",
        "app_open": "🌐 Open the full {app} experience:",
        "open_mini_app": "Open Mini App",
        "app_unavailable": "🌐 The Mini App address is not set yet. It appears here after the administrator connects it.",
        "search_prompt": "🔎 Send the anime name you are looking for.",
        "search_min": "Give me at least 2 characters 🙂",
        "search_none": "No anime found for <b>{query}</b>. Try another name.",
        "search_results": "Results for “{query}”",
        "nothing_found": "Nothing found here yet.",
        "catalog_title": "🗂 Catalog — {total} titles",
        "genre_not_found": "Genre not found",
        "anime_year": "📅 Anime from {year}",
        "status_anime": "🏷 {status} anime",
        "choose_genre": "🎭 <b>Choose a genre</b>",
        "choose_year": "📅 <b>Choose a release year</b>",
        "choose_category": "🏷 <b>Choose a category</b>",
        "anime_not_found": "Anime not found",
        "watch_share": "Watch {title} on {app}",
        "fav_added": "Added to favorites ⭐",
        "fav_removed": "Removed from favorites",
        "favs_title": "⭐ Your favorites ({count})",
        "recent_title": "🕘 <b>Recently viewed</b>",
        "recent_empty": "Nothing yet — open an anime first.",
        "profile_points": "🏅 Points:",
        "profile_rank": "🏆 Leaderboard rank:",
        "profile_favorites": "⭐ Favorites:",
        "profile_viewed": "🕘 Viewed:",
        "profile_invited": "🎁 Invited friends:",
        "profile_joined": "📅 Joined:",
        "ref_title": "🎁 <b>Invite friends, earn points</b>",
        "ref_body": "Share your personal link. You get <b>{points} points</b> for each friend who joins.",
        "ref_invited": "👥 Invited:",
        "ref_points": "🏅 Your points:",
        "ref_share_text": "Join {app} with me",
        "notif_title": "🔔 <b>Notifications</b>",
        "notif_empty": "You have no notifications yet.",
        "verified": "Verified ✅",
        "sub_confirmed": "✅ Subscription confirmed. Welcome!",
        "sub_still": "You still need to subscribe to all channels",
        "unknown_command": "Unknown command. Use /help to see what I can do.",
        "banned": "🚫 Your account is restricted.",
        "banned_alert": "Your account is restricted.",
        "lang_choose": "🌐 <b>Choose your language</b>\n\nThe app, bot and notifications use this language.",
        "lang_saved": "Language saved ✅",
        "lang_title": "🌐 <b>Language</b>",
        "settings_title": "⚙️ <b>Settings</b>",
        "ep_n": "📺 <b>Episode {number}</b> — {title}",
        "ep_minutes": "⏱ {minutes} min",
        "ep_open_app": "🌐 Open in Mini App",
        "ep_share": "📤 Share with a friend",
        "ep_missing": "⚠️ No video uploaded for this episode yet.",
        "ep_failed_title": "⚠️ <b>Could not send the video.</b>",
        "ep_failed_body": "The file was deleted, is protected, or the bot has no access.\nTell an administrator.",
        "ep_error": "⚠️ Unexpected error. Try again later.",
        "ep_not_found": "⚠️ Episode not found.",
        "ep_sending": "Sending video…",
        "eps_title": "📺 <b>{title}</b> — episodes",
        "eps_hint": "Choose one. The video is sent inside Telegram.",
        "eps_empty": "No episodes yet.",
        "admin_panel": "🛠 <b>Admin panel</b>\n\nAdd an anime or upload episodes to an existing one.",
    },
}


def t(lang: str | None, key: str, **kwargs: Any) -> str:
    """Return the translated text for ``key``. Falls back to Uzbek, then to the key."""
    code = normalize_language(lang)
    text = TEXTS.get(code, {}).get(key) or TEXTS[DEFAULT_LANGUAGE].get(key) or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError):
            return text
    return text


def status_label(lang: str | None, status: str | None) -> str:
    return t(lang, f"status_{status or 'ongoing'}")


def dubbing_label(code: str | None) -> str:
    return DUBBING_LABELS.get(code or "", code or "")

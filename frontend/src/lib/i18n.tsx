import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { endpoints } from "./api";
import { useAuth } from "./auth";

export type Lang = "uz" | "ru" | "en";

export const LANGUAGES: { code: Lang; label: string; flag: string }[] = [
  { code: "uz", label: "O‘zbekcha", flag: "🇺🇿" },
  { code: "ru", label: "Русский", flag: "🇷🇺" },
  { code: "en", label: "English", flag: "🇬🇧" },
];

const STORAGE_KEY = "aniverse_lang";
export const DEFAULT_LANG: Lang = "uz";

type Vars = Record<string, string | number>;

// Translations are keyed by the English source text, so a missing key still reads well.
const messages: Record<"uz" | "ru", Record<string, string>> = {
  uz: {
    Home: "Asosiy",
    Catalog: "Katalog",
    Search: "Qidiruv",
    Favorites: "Sevimlilar",
    Profile: "Profil",
    "Inside Telegram": "Telegram ichida",
    Featured: "Tanlangan",
    "Watch now": "Tomosha qilish",
    Details: "Batafsil",
    "Continue watching": "Tomoshani davom ettirish",
    History: "Tarix",
    "Trending now": "Hozir mashhur",
    "Fresh releases": "Yangi chiqqanlar",
    "See all": "Barchasi",
    "Browse by genre": "Janr bo‘yicha",
    "All genres": "Barcha janrlar",
    "Invite friends": "Do‘stlarni taklif qilish",
    "Share anime. Earn points.": "Anime ulashing. Ball yig‘ing.",
    "Climb the leaderboard.": "Reytingda yuqoriga chiqing.",
    "Your personal invite link is ready.": "Shaxsiy taklif havolangiz tayyor.",
    "Get my link →": "Havolamni olish →",
    "Media links point to legally licensed sources.": "Media havolalar faqat litsenziyalangan manbalarga ishora qiladi.",
    "Loading": "Yuklanmoqda",
    "Something went wrong": "Xatolik yuz berdi",
    "Try again": "Qayta urinish",
    "Open this app inside Telegram to sign in.": "Kirish uchun ilovani Telegram ichida oching.",
    "Continue as guest": "Mehmon sifatida davom etish",
    "Rank #{rank} • {points} points": "#{rank}-o‘rin • {points} ball",
    Viewed: "Ko‘rilgan",
    Invited: "Taklif qilingan",
    "My favorites": "Sevimlilarim",
    "Friends & referrals": "Do‘stlar va takliflar",
    Notifications: "Bildirishnomalar",
    "Your invite link": "Taklif havolangiz",
    "Share invite": "Taklifni ulashish",
    Leaderboard: "Reyting",
    "Member since": "A’zo bo‘lgan",
    Bot: "Bot",
    "Join AniVerse with me": "AniVerse’ga men bilan qo‘shiling",
    Friends: "Do‘stlar",
    "Invite friends and climb the leaderboard.": "Do‘stlarni taklif qiling va reytingda ko‘tariling.",
    "Your referral link": "Sizning taklif havolangiz",
    Share: "Ulashish",
    Copied: "Nusxalandi",
    "Copy link": "Havolani nusxalash",
    Points: "Ballar",
    Rank: "O‘rin",
    "Leaderboard is empty": "Reyting bo‘sh",
    "Be the first to invite a friend.": "Birinchi bo‘lib do‘stingizni taklif qiling.",
    you: "siz",
    member: "a’zo",
    "{count} invited": "{count} taklif",
    "{count} pts": "{count} ball",
    "Your friends": "Do‘stlaringiz",
    "No friends yet": "Hozircha do‘stlar yo‘q",
    "Share your link to invite your first friend.": "Birinchi do‘stingizni taklif qilish uchun havolani ulashing.",
    Popular: "Mashhur",
    "Top rated": "Eng yuqori baho",
    Newest: "Eng yangi",
    "A–Z": "A–Z",
    "Loading titles…": "Animelar yuklanmoqda…",
    "{total} titles available": "{total} ta anime mavjud",
    All: "Barchasi",
    "All years": "Barcha yillar",
    "Clear filters ✕": "Filtrlarni tozalash ✕",
    "No title matches these filters": "Bu filtrlarga mos anime yo‘q",
    "Try another genre or year.": "Boshqa janr yoki yilni sinab ko‘ring.",
    "Loading…": "Yuklanmoqda…",
    "Load more ({left} left)": "Yana yuklash ({left} qoldi)",
    "Load more": "Yana yuklash",
    Dubbing: "Ovoz",
    "All dubbing": "Barcha ovozlar",
    "Find any title in the catalog.": "Katalogdan istalgan animeni toping.",
    "Anime name or keyword…": "Anime nomi yoki kalit so‘z…",
    "Popular genres": "Mashhur janrlar",
    "Start typing to search": "Qidirish uchun yozing",
    "Search by title, alternative name or keyword.": "Nom, alternativ nom yoki kalit so‘z bo‘yicha qidiring.",
    Searching: "Qidirilmoqda",
    "Search failed": "Qidiruv amalga oshmadi",
    "No results for “{query}”": "“{query}” bo‘yicha natija yo‘q",
    "Check the spelling or try a shorter keyword.": "Imloni tekshiring yoki qisqaroq so‘z kiriting.",
    "{count} results": "{count} natija",
    "{count} saved titles": "{count} ta saqlangan anime",
    "Loading your list…": "Ro‘yxat yuklanmoqda…",
    "No favorites yet": "Hozircha sevimlilar yo‘q",
    "Tap the heart on any anime to save it here.": "Saqlash uchun istalgan animedagi yurakni bosing.",
    "Browse catalog": "Katalogni ko‘rish",
    Genres: "Janrlar",
    "Explore the catalog by mood and theme.": "Katalogni kayfiyat va mavzu bo‘yicha o‘rganing.",
    "{count} titles": "{count} ta anime",
    "{count} unread": "{count} o‘qilmagan",
    "You are all caught up": "Hammasi o‘qilgan",
    "Mark all read": "Barchasini o‘qilgan qilish",
    "Could not load notifications": "Bildirishnomalarni yuklab bo‘lmadi",
    "Loading notifications": "Bildirishnomalar yuklanmoqda",
    "No notifications yet": "Hozircha bildirishnoma yo‘q",
    "New anime and episode alerts will show up here.": "Yangi anime va qismlar haqidagi xabarlar shu yerda chiqadi.",
    "just now": "hozir",
    "{count}m ago": "{count} daq. oldin",
    "{count}h ago": "{count} soat oldin",
    "{count}d ago": "{count} kun oldin",
    Back: "Orqaga",
    Synopsis: "Tavsif",
    "Read more": "Ko‘proq",
    "Show less": "Kamroq",
    Studio: "Studiya",
    Language: "Til",
    "Age rating": "Yosh chegarasi",
    Subtitles: "Subtitrlar",
    Views: "Ko‘rishlar",
    Episodes: "Qismlar",
    "No episodes yet": "Hozircha qismlar yo‘q",
    "Episodes will appear here once they are uploaded.": "Qismlar yuklangach shu yerda chiqadi.",
    "Start watching": "Tomosha qilishni boshlash",
    "View episodes": "Qismlarni ko‘rish",
    Save: "Saqlash",
    Saved: "Saqlangan",
    "Added to favorites ♥": "Sevimlilarga qo‘shildi ♥",
    "Removed from favorites": "Sevimlilardan olib tashlandi",
    "Sign in again to save favorites": "Sevimlilarni saqlash uchun qayta kiring",
    "Could not update favorites": "Sevimlilarni yangilab bo‘lmadi",
    "This episode has no video yet. It will be added soon.": "Bu qismda hali video yo‘q. Tez orada qo‘shiladi.",
    "Episodes will be added soon.": "Qismlar tez orada qo‘shiladi.",
    "Watch {title} on AniVerse": "“{title}” — AniVerse’da tomosha qiling",
    Soon: "Tez orada",
    "Streams and download links come from legally licensed sources only.":
      "Oqim va yuklab olish havolalari faqat litsenziyalangan manbalardan olinadi.",
    "Could not load this anime": "Animani yuklab bo‘lmadi",
    "Could not load catalog": "Katalogni yuklab bo‘lmadi",
    "Could not load profile": "Profilni yuklab bo‘lmadi",
    "{count} episodes": "{count} qism",
    "{count} ep": "{count} qism",
    "Interface language": "Interfeys tili",
    Language2: "Til",
    "Choose the language of the app": "Ilova tilini tanlang",
    "Language saved": "Til saqlandi",
    Settings: "Sozlamalar",
    Anime: "Anime",
  },
  ru: {
    Home: "Главная",
    Catalog: "Каталог",
    Search: "Поиск",
    Favorites: "Избранное",
    Profile: "Профиль",
    "Inside Telegram": "Внутри Telegram",
    Featured: "Рекомендуем",
    "Watch now": "Смотреть",
    Details: "Подробнее",
    "Continue watching": "Продолжить просмотр",
    History: "История",
    "Trending now": "Сейчас популярно",
    "Fresh releases": "Новые релизы",
    "See all": "Все",
    "Browse by genre": "По жанрам",
    "All genres": "Все жанры",
    "Invite friends": "Пригласить друзей",
    "Share anime. Earn points.": "Делитесь аниме. Получайте баллы.",
    "Climb the leaderboard.": "Поднимайтесь в рейтинге.",
    "Your personal invite link is ready.": "Ваша личная ссылка готова.",
    "Get my link →": "Получить ссылку →",
    "Media links point to legally licensed sources.": "Медиа-ссылки ведут только на лицензированные источники.",
    Loading: "Загрузка",
    "Something went wrong": "Что-то пошло не так",
    "Try again": "Повторить",
    "Open this app inside Telegram to sign in.": "Откройте приложение в Telegram, чтобы войти.",
    "Continue as guest": "Продолжить как гость",
    "Rank #{rank} • {points} points": "Место #{rank} • {points} баллов",
    Viewed: "Просмотрено",
    Invited: "Приглашено",
    "My favorites": "Моё избранное",
    "Friends & referrals": "Друзья и рефералы",
    Notifications: "Уведомления",
    "Your invite link": "Ваша ссылка для приглашений",
    "Share invite": "Поделиться",
    Leaderboard: "Рейтинг",
    "Member since": "С нами с",
    Bot: "Бот",
    "Join AniVerse with me": "Присоединяйтесь ко мне в AniVerse",
    Friends: "Друзья",
    "Invite friends and climb the leaderboard.": "Приглашайте друзей и поднимайтесь в рейтинге.",
    "Your referral link": "Ваша реферальная ссылка",
    Share: "Поделиться",
    Copied: "Скопировано",
    "Copy link": "Копировать ссылку",
    Points: "Баллы",
    Rank: "Место",
    "Leaderboard is empty": "Рейтинг пуст",
    "Be the first to invite a friend.": "Пригласите друга первым.",
    you: "вы",
    member: "участник",
    "{count} invited": "{count} приглашено",
    "{count} pts": "{count} баллов",
    "Your friends": "Ваши друзья",
    "No friends yet": "Друзей пока нет",
    "Share your link to invite your first friend.": "Поделитесь ссылкой, чтобы пригласить первого друга.",
    Popular: "Популярные",
    "Top rated": "Лучшие",
    Newest: "Новые",
    "A–Z": "А–Я",
    "Loading titles…": "Загрузка тайтлов…",
    "{total} titles available": "Доступно {total} тайтлов",
    All: "Все",
    "All years": "Все годы",
    "Clear filters ✕": "Сбросить фильтры ✕",
    "No title matches these filters": "Нет тайтлов по этим фильтрам",
    "Try another genre or year.": "Попробуйте другой жанр или год.",
    "Loading…": "Загрузка…",
    "Load more ({left} left)": "Показать ещё ({left} осталось)",
    "Load more": "Показать ещё",
    Dubbing: "Озвучка",
    "All dubbing": "Любая озвучка",
    "Find any title in the catalog.": "Найдите любой тайтл в каталоге.",
    "Anime name or keyword…": "Название аниме или ключевое слово…",
    "Popular genres": "Популярные жанры",
    "Start typing to search": "Начните вводить запрос",
    "Search by title, alternative name or keyword.": "Ищите по названию, альтернативному названию или слову.",
    Searching: "Идёт поиск",
    "Search failed": "Поиск не удался",
    "No results for “{query}”": "Нет результатов по «{query}»",
    "Check the spelling or try a shorter keyword.": "Проверьте написание или введите более короткое слово.",
    "{count} results": "{count} результатов",
    "{count} saved titles": "{count} сохранённых тайтлов",
    "Loading your list…": "Загрузка списка…",
    "No favorites yet": "В избранном пока пусто",
    "Tap the heart on any anime to save it here.": "Нажмите на сердце у аниме, чтобы сохранить его.",
    "Browse catalog": "Открыть каталог",
    Genres: "Жанры",
    "Explore the catalog by mood and theme.": "Изучайте каталог по настроению и теме.",
    "{count} titles": "{count} тайтлов",
    "{count} unread": "{count} непрочитанных",
    "You are all caught up": "Всё прочитано",
    "Mark all read": "Прочитать все",
    "Could not load notifications": "Не удалось загрузить уведомления",
    "Loading notifications": "Загрузка уведомлений",
    "No notifications yet": "Уведомлений пока нет",
    "New anime and episode alerts will show up here.": "Здесь появятся новости об аниме и сериях.",
    "just now": "только что",
    "{count}m ago": "{count} мин назад",
    "{count}h ago": "{count} ч назад",
    "{count}d ago": "{count} дн назад",
    Back: "Назад",
    Synopsis: "Описание",
    "Read more": "Читать далее",
    "Show less": "Свернуть",
    Studio: "Студия",
    Language: "Язык",
    "Age rating": "Возрастной рейтинг",
    Subtitles: "Субтитры",
    Views: "Просмотры",
    Episodes: "Серии",
    "No episodes yet": "Серий пока нет",
    "Episodes will appear here once they are uploaded.": "Серии появятся здесь после загрузки.",
    "Start watching": "Начать просмотр",
    "View episodes": "Смотреть серии",
    Save: "Сохранить",
    Saved: "Сохранено",
    "Added to favorites ♥": "Добавлено в избранное ♥",
    "Removed from favorites": "Удалено из избранного",
    "Sign in again to save favorites": "Войдите снова, чтобы сохранять избранное",
    "Could not update favorites": "Не удалось обновить избранное",
    "This episode has no video yet. It will be added soon.": "У этой серии пока нет видео. Скоро добавим.",
    "Episodes will be added soon.": "Серии скоро появятся.",
    "Watch {title} on AniVerse": "Смотрите «{title}» в AniVerse",
    Soon: "Скоро",
    "Streams and download links come from legally licensed sources only.":
      "Потоки и ссылки на скачивание берутся только из лицензированных источников.",
    "Could not load this anime": "Не удалось загрузить аниме",
    "Could not load catalog": "Не удалось загрузить каталог",
    "Could not load profile": "Не удалось загрузить профиль",
    "{count} episodes": "{count} серий",
    "{count} ep": "{count} сер.",
    "Interface language": "Язык интерфейса",
    Language2: "Язык",
    "Choose the language of the app": "Выберите язык приложения",
    "Language saved": "Язык сохранён",
    Settings: "Настройки",
    Anime: "Аниме",
  },
};

export function translate(lang: Lang, key: string, vars?: Vars): string {
  let text = lang === "en" ? key : messages[lang]?.[key] ?? key;
  if (vars) {
    for (const [name, value] of Object.entries(vars)) text = text.split(`{${name}}`).join(String(value));
  }
  return text;
}

type I18nState = {
  lang: Lang;
  setLang: (lang: Lang) => void;
  t: (key: string, vars?: Vars) => string;
};

const I18nContext = createContext<I18nState | null>(null);

function storedLang(): Lang | null {
  const raw = localStorage.getItem(STORAGE_KEY);
  return raw === "uz" || raw === "ru" || raw === "en" ? raw : null;
}

export function I18nProvider({ children }: { children: ReactNode }) {
  const { profile } = useAuth();
  const [lang, setLangState] = useState<Lang>(() => storedLang() ?? DEFAULT_LANG);

  // The saved server preference wins when the profile loads.
  useEffect(() => {
    const saved = profile?.user.language;
    if (saved === "uz" || saved === "ru" || saved === "en") {
      setLangState(saved);
      localStorage.setItem(STORAGE_KEY, saved);
    }
  }, [profile?.user.language]);

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  const setLang = useCallback((next: Lang) => {
    setLangState(next);
    localStorage.setItem(STORAGE_KEY, next);
    endpoints.setLanguage(next).catch(() => undefined);
  }, []);

  const t = useCallback((key: string, vars?: Vars) => translate(lang, key, vars), [lang]);

  const value = useMemo(() => ({ lang, setLang, t }), [lang, setLang, t]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n() {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n must be used inside I18nProvider");
  return ctx;
}

export function LanguagePicker({ compact = false }: { compact?: boolean }) {
  const { lang, setLang, t } = useI18n();
  return (
    <div className={compact ? "flex gap-1.5" : "grid grid-cols-3 gap-2"}>
      {LANGUAGES.map((item) => (
        <button
          key={item.code}
          type="button"
          onClick={() => setLang(item.code)}
          aria-pressed={lang === item.code}
          className={`rounded-xl border px-2.5 py-2 text-xs font-semibold transition active:scale-95 ${
            lang === item.code
              ? "border-bloom-500/60 bg-bloom-500/15 text-bloom-200"
              : "border-white/10 bg-white/[0.04] text-white/60"
          }`}
          title={t("Interface language")}
        >
          <span className="mr-1">{item.flag}</span>
          {item.label}
        </button>
      ))}
    </div>
  );
}

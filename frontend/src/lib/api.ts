export type Genre = { id: number; name: string; slug: string; emoji: string | null };
export type GenreWithCount = Genre & { count: number };

export type AnimeCard = {
  id: number;
  slug: string;
  title: string;
  alt_title: string | null;
  poster_url: string | null;
  year: number;
  rating: number;
  episodes_total: number;
  status: string;
  dubbing_languages: string[];
  genres: Genre[];
  is_favorite: boolean;
};

export type Episode = {
  id: number;
  number: number;
  title: string;
  description: string | null;
  thumbnail_url: string | null;
  video_url: string | null;
  duration: number;
  air_date: string | null;
  is_published: boolean;
  storage?: string;
  telegram_media_kind?: string | null;
  telegram_file_name?: string | null;
  telegram_file_size?: number | null;
  has_telegram_video?: boolean;
  telegram_link?: string | null;
};

export type AnimeDetail = AnimeCard & {
  description: string;
  cover_url: string | null;
  language: string;
  subtitle_languages: string[];
  age_rating: string | null;
  studio: string | null;
  legal_source_url: string | null;
  views_count: number;
  episodes: Episode[];
  created_at: string;
};

export type Page = { items: AnimeCard[]; total: number; page: number; limit: number; pages: number };

export type FilterOptions = {
  genres: GenreWithCount[];
  years: number[];
  statuses: string[];
  dubbing_languages: string[];
};

export type Profile = {
  user: {
    id: number;
    telegram_id: number;
    username: string | null;
    first_name: string;
    last_name: string | null;
    photo_url: string | null;
    language: string | null;
    referral_code: string;
    points: number;
    is_banned: boolean;
    is_admin: boolean;
    created_at: string;
  };
  stats: { favorites: number; recently_viewed: number; referrals: number; points: number; rank: number };
  bot_username: string;
  miniapp_url: string;
  referral_link: string;
  share_link: string;
};

export type Notification = {
  id: number;
  kind: string;
  title: string;
  body: string;
  anime_id: number | null;
  is_read: boolean;
  created_at: string;
};

const TOKEN_KEY = "animeverse_token";
export const API_BASE = (import.meta.env.VITE_API_URL as string | undefined) || "";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}
export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (res.status === 204) return undefined as T;
  const text = await res.text();
  const data = text ? JSON.parse(text) : null;
  if (!res.ok) {
    const detail = typeof data?.detail === "string" ? data.detail : "Something went wrong";
    if (res.status === 401) setToken(null);
    throw new ApiError(res.status, detail);
  }
  return data as T;
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body?: unknown) =>
    request<T>(path, { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) }),
  del: <T>(path: string) => request<T>(path, { method: "DELETE" }),
  put: <T>(path: string, body: unknown) => request<T>(path, { method: "PUT", body: JSON.stringify(body) }),
};

export const endpoints = {
  authStatus: () => api.get<{ telegram_configured: boolean; dev_auth: boolean; bot_username: string }>("/api/auth/status"),
  telegramLogin: (init_data: string, start_param?: string) =>
    api.post<{ access_token: string; profile: Profile }>("/api/auth/telegram", { init_data, start_param }),
  devLogin: () => api.post<{ access_token: string; profile: Profile }>("/api/auth/dev", { telegram_id: 100000001, first_name: "Guest" }),
  profile: () => api.get<Profile>("/api/auth/me"),
  home: () =>
    api.get<{
      featured: AnimeDetail[];
      trending: AnimeCard[];
      new_releases: AnimeCard[];
      continue_watching: AnimeCard[];
      genres: GenreWithCount[];
    }>("/api/home"),
  catalog: (params: Record<string, string | number | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== null) qs.set(k, String(v));
    });
    return api.get<Page>(`/api/anime?${qs.toString()}`);
  },
  filters: () =>
    api.get<{ genres: GenreWithCount[]; years: number[]; statuses: string[]; dubbing_languages: string[] }>(
      "/api/filters",
    ),
  setLanguage: (language: string) => api.put<{ language: string }>("/api/me/language", { language }),
  anime: (slug: string) => api.get<AnimeDetail>(`/api/anime/${slug}`),
  suggest: (q: string) =>
    api.get<{ id: number; slug: string; title: string; poster_url: string | null; year: number }[]>(
      `/api/search/suggest?q=${encodeURIComponent(q)}`,
    ),
  favorites: () => api.get<{ items: AnimeCard[]; total: number }>("/api/favorites"),
  addFavorite: (id: number) => api.post<{ favorite: boolean }>(`/api/favorites/${id}`),
  removeFavorite: (id: number) => api.del<{ favorite: boolean }>(`/api/favorites/${id}`),
  recent: () => api.get<{ viewed_at: string; anime: AnimeCard }[]>("/api/me/recent"),
  stats: () =>
    api.get<{ favorites: number; recently_viewed: number; referrals: number; points: number; rank: number }>(
      "/api/me/stats",
    ),
  notifications: () => api.get<Notification[]>("/api/notifications"),
  unread: () => api.get<{ unread: number }>("/api/notifications/unread"),
  readNotification: (id: number) => api.post<{ ok: boolean }>(`/api/notifications/${id}/read`),
  readAll: () => api.post<{ ok: boolean }>("/api/notifications/read-all"),
  referrals: () => api.get<{ name: string; username: string | null; joined_at: string; points: number }[]>("/api/me/referrals"),
  leaderboard: () =>
    api.get<{ rank: number; name: string; username: string | null; points: number; referrals: number; is_me: boolean }[]>(
      "/api/referrals/leaderboard",
    ),
  subscription: () =>
    api.get<{ mandatory: boolean; subscribed: boolean; channels: { id: number; title: string; invite_link: string }[] }>(
      "/api/subscription/status",
    ),
  checkSubscription: () =>
    api.post<{ mandatory: boolean; subscribed: boolean; channels: { id: number; title: string; invite_link: string }[] }>(
      "/api/subscription/check",
    ),
};

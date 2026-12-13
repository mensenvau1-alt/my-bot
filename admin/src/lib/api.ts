export type Admin = { id: number; email: string; name: string; role: string };

export type Genre = { id: number; name: string; slug: string; emoji: string | null };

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
  has_telegram_video?: boolean;
  telegram_link?: string | null;
};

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

export type AnimeDetail = AnimeCard & {
  description: string;
  cover_url: string | null;
  language: string;
  dubbing_languages: string[];
  subtitle_languages: string[];
  age_rating: string | null;
  studio: string | null;
  legal_source_url: string | null;
  views_count: number;
  episodes: Episode[];
  created_at: string;
};

export type Channel = {
  id: number;
  chat_id: string;
  title: string;
  username: string | null;
  invite_link: string;
  require_subscription: boolean;
  auto_post: boolean;
  is_active: boolean;
  created_at: string;
};

export type ChannelPost = {
  id: number;
  anime_id: number | null;
  channel_id: number;
  kind: string;
  status: string;
  message_id: number | null;
  scheduled_at: string | null;
  sent_at: string | null;
  error: string | null;
  created_at: string;
};

export type Stats = {
  total_users: number;
  active_users: number;
  new_users_today: number;
  banned_users: number;
  total_anime: number;
  total_episodes: number;
  total_favorites: number;
  total_views: number;
  total_channels: number;
  scheduled_posts: number;
  sent_posts: number;
  top_anime: { id: number; title: string; views: number; rating: number }[];
  signups_7d: { date: string; count: number }[];
  recent_users: { id: number; name: string; username: string | null; created_at: string }[];
};

export type AdminUser = {
  id: number;
  telegram_id: number;
  username: string | null;
  first_name: string;
  last_name: string | null;
  photo_url: string | null;
  referral_code: string;
  points: number;
  is_banned: boolean;
  is_admin: boolean;
  created_at: string;
  views: number;
};

export type Broadcast = {
  id: number;
  text: string;
  image_url: string | null;
  status: string;
  sent_count: number;
  failed_count: number;
  created_by: string | null;
  created_at: string;
};

export type Settings = {
  mandatory_subscription: boolean;
  referral_points: number;
  referral_welcome_text: string;
  notifications_enabled: boolean;
  maintenance_mode: boolean;
  bot_welcome_text: string;
  bot_username: string;
  bot_configured: boolean;
};

export type LogEntry = {
  id: number;
  level: string;
  source: string;
  message: string;
  meta: Record<string, unknown> | null;
  created_at: string;
};

const TOKEN_KEY = "animeverse_admin_token";
const API_BASE = (import.meta.env.VITE_API_URL as string | undefined) || "";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}
export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const text = await res.text();
  const data = text ? JSON.parse(text) : null;
  if (!res.ok) {
    if (res.status === 401) {
      setToken(null);
      if (!path.includes("/auth/login")) window.location.href = "/login";
    }
    const detail = typeof data?.detail === "string" ? data.detail : `Request failed (${res.status})`;
    throw new Error(detail);
  }
  return data as T;
}

export const adminApi = {
  login: (email: string, password: string) =>
    request<{ admin: Admin; access_token: string }>("/api/admin/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  me: () => request<{ admin: Admin }>("/api/admin/auth/me"),
  stats: () => request<Stats>("/api/admin/stats"),

  animeList: (q = "", page = 1) =>
    request<{ items: AnimeCard[]; total: number; page: number; limit: number }>(
      `/api/admin/anime?q=${encodeURIComponent(q)}&page=${page}&limit=20`,
    ),
  anime: (id: number) => request<AnimeDetail>(`/api/admin/anime/${id}`),
  createAnime: (body: unknown) => request<AnimeDetail>("/api/admin/anime", { method: "POST", body: JSON.stringify(body) }),
  updateAnime: (id: number, body: unknown) =>
    request<AnimeDetail>(`/api/admin/anime/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  deleteAnime: (id: number) => request<{ ok: boolean }>(`/api/admin/anime/${id}`, { method: "DELETE" }),
  publishAnime: (id: number, channel_ids: number[], scheduled_at?: string | null) =>
    request<ChannelPost[]>(`/api/admin/anime/${id}/publish`, {
      method: "POST",
      body: JSON.stringify({ channel_ids, scheduled_at }),
    }),

  episodes: (animeId: number) => request<Episode[]>(`/api/admin/anime/${animeId}/episodes`),
  createEpisode: (animeId: number, body: unknown) =>
    request<Episode>(`/api/admin/anime/${animeId}/episodes`, { method: "POST", body: JSON.stringify(body) }),
  updateEpisode: (id: number, body: unknown) =>
    request<Episode>(`/api/admin/episodes/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  deleteEpisode: (id: number) => request<{ ok: boolean }>(`/api/admin/episodes/${id}`, { method: "DELETE" }),
  announceEpisode: (id: number) => request<{ ok: boolean }>(`/api/admin/episodes/${id}/announce`, { method: "POST" }),

  genres: () => request<Genre[]>("/api/admin/genres"),
  createGenre: (body: unknown) => request<Genre>("/api/admin/genres", { method: "POST", body: JSON.stringify(body) }),
  updateGenre: (id: number, body: unknown) =>
    request<Genre>(`/api/admin/genres/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  deleteGenre: (id: number) => request<{ ok: boolean }>(`/api/admin/genres/${id}`, { method: "DELETE" }),

  upload: async (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<{ url: string }>("/api/admin/upload", { method: "POST", body: form });
  },

  channels: () => request<Channel[]>("/api/admin/channels"),
  createChannel: (body: unknown) => request<Channel>("/api/admin/channels", { method: "POST", body: JSON.stringify(body) }),
  updateChannel: (id: number, body: unknown) =>
    request<Channel>(`/api/admin/channels/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  deleteChannel: (id: number) => request<{ ok: boolean }>(`/api/admin/channels/${id}`, { method: "DELETE" }),
  verifyChannel: (id: number) =>
    request<{ ok: boolean; bot_is_admin: boolean; message: string }>(`/api/admin/channels/${id}/verify`, { method: "POST" }),

  posts: () => request<ChannelPost[]>("/api/admin/posts"),
  publishPost: (id: number) => request<ChannelPost>(`/api/admin/posts/${id}/publish`, { method: "POST" }),
  reschedulePost: (id: number, scheduledAt: string) =>
    request<ChannelPost>(`/api/admin/posts/${id}/reschedule`, {
      method: "POST",
      body: JSON.stringify({ scheduled_at: scheduledAt }),
    }),
  deletePost: (id: number) => request<{ ok: boolean }>(`/api/admin/posts/${id}`, { method: "DELETE" }),

  users: (q = "", page = 1, banned?: boolean) =>
    request<{ items: AdminUser[]; total: number; page: number; limit: number }>(
      `/api/admin/users?q=${encodeURIComponent(q)}&page=${page}${banned === undefined ? "" : `&banned=${banned}`}`,
    ),
  banUser: (id: number, reason: string) =>
    request<{ ok: boolean }>(`/api/admin/users/${id}/ban`, { method: "POST", body: JSON.stringify({ reason }) }),
  unbanUser: (id: number) => request<{ ok: boolean }>(`/api/admin/users/${id}/unban`, { method: "POST" }),

  broadcasts: () => request<Broadcast[]>("/api/admin/broadcasts"),
  sendBroadcast: (body: unknown) =>
    request<Broadcast>("/api/admin/broadcasts", { method: "POST", body: JSON.stringify(body) }),

  settings: () => request<Settings>("/api/admin/settings"),
  saveSettings: (body: unknown) => request<Settings>("/api/admin/settings", { method: "PUT", body: JSON.stringify(body) }),

  logs: (level = "") => request<LogEntry[]>(`/api/admin/logs${level ? `?level=${level}` : ""}`),
};

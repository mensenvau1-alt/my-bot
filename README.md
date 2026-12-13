# AniVerse — Professional Anime Telegram Platform

A production-ready anime platform for Telegram with three parts:

1. **Telegram bot** (aiogram 3) — catalog, search, favorites, profile, referrals, subscriptions, notifications.
2. **Telegram Mini App** (React + TypeScript + Tailwind) — premium dark streaming-style interface that opens inside Telegram.
3. **Admin dashboard** (React + TypeScript + Tailwind) — catalog, episodes, channels, users, broadcasts, settings, logs.

Backend: **FastAPI + SQLAlchemy 2 (async) + PostgreSQL/SQLite + Redis (optional) + APScheduler**.
Telegram auth is verified on the server with HMAC-SHA256 over `initData`. The bot token never reaches a browser.

> **Legal note:** the platform stores titles, metadata and links. Add only media you have the right to distribute. Links in the admin panel are meant for legally licensed sources.

---

## 1. Architecture

```
Telegram ──► bot (aiogram, webhook/polling) ─┐
Telegram ──► Mini App (React SPA) ───────────┼──► FastAPI REST API ──► SQLAlchemy ──► PostgreSQL
Browser  ──► Admin dashboard (React SPA) ────┘         │                    │
                                                       ├─ scheduler (channel posts)
                                                       ├─ Redis cache (optional)
                                                       └─ Telegram Bot API (posts, membership, broadcast)
```

```
backend/
  app/
    main.py              FastAPI app, middleware, static uploads
    core/                settings, Telegram auth, tokens, logging
    db/                  async engine, models seed
    models.py            all SQLAlchemy models
    schemas.py           request/response models
    api/                 routes: auth, catalog, me, admin, bot webhook
    services/            telegram client, posting, subscription, referral, cache, settings
    bot/                 aiogram handlers, keyboards, middleware, webhook/polling runner
    tasks/scheduler.py    APScheduler job that publishes due posts
  alembic/               migrations
  tests/                 API + security test suite
frontend/                Telegram Mini App
admin/                   Admin dashboard
deploy/                  nginx config examples
docker-compose.yml       backend + Postgres + Redis + both frontends
```

### Data model (main tables)

| Table | Purpose |
|---|---|
| `users` | Telegram profile, referral code/referrer, points, ban state |
| `anime` | title, alt title, poster/cover, year, rating, status, language, subtitles, studio, legal link |
| `genres`, `anime_genres` | many-to-many genres |
| `episodes` | number, title, video link, duration, air date, publish flag |
| `favorites`, `anime_views` | favorites and recently viewed |
| `channels` | Telegram channel, auto-post and mandatory-subscription flags |
| `channel_posts` | posting history, schedule, status, errors, Telegram message id |
| `notifications`, `broadcasts` | in-app inbox and broadcast history |
| `app_settings` | mandatory subscription, referral points, bot text |
| `admin_users`, `audit_logs` | admin accounts (roles) and audit trail |

---

## 2. Quick start with Docker

```bash
cp .env.example .env
# edit .env: SECRET_KEY, WEBHOOK_SECRET, POSTGRES_PASSWORD, ADMIN_EMAIL, ADMIN_PASSWORD
# add BOT_TOKEN and BOT_USERNAME when you have them
docker compose up -d --build
```

| Service | URL |
|---|---|
| API docs | http://localhost:8000/docs |
| Mini App | http://localhost:3000 |
| Admin | http://localhost:3001 |
| Health | http://localhost:8000/health |

Migrations run automatically (`alembic upgrade head`). The first admin is created from `ADMIN_EMAIL` / `ADMIN_PASSWORD`.
Demo anime, genres and episodes are seeded once, with generated posters in `backend/uploads/seed`.

For production, put a TLS reverse proxy in front of 3000/3001/8000 and set the public URLs in `.env`
(`BACKEND_URL`, `MINIAPP_URL`, `ADMIN_URL`). `BACKEND_URL` must be public HTTPS because Telegram calls the webhook.

### Local development (no Docker)

```bash
# Backend (Python 3.12)
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                 # SQLite default, DEV_AUTH=true
uvicorn app.main:app --reload --port 8000

# Mini App
cd frontend
npm install
npm run dev                          # http://localhost:3000 (proxies /api and /uploads to :8000)

# Admin
cd admin
npm install
npm run dev                          # http://localhost:3001
```

Without a bot token, `DEV_AUTH=true` lets the Mini App sign in as a guest user (development only).
Set `DEV_AUTH=false` in production.

---

## 3. Telegram setup (required for real users)

1. **Create the bot** with [@BotFather](https://t.me/BotFather): `/newbot` → copy the token into `BOT_TOKEN`.
   Set `BOT_USERNAME` to the bot username without `@`.
2. **Set a public backend URL** (`BACKEND_URL=https://…`) and `WEBHOOK_SECRET`.
   The backend registers `https://<BACKEND_URL>/api/bot/webhook/<WEBHOOK_SECRET>` on start-up.
   You can re-register manually: `POST /api/bot/setup`. For local testing use a tunnel (e.g. ngrok) or
   `BOT_POLLING=true` and run `python -m app.bot.worker` instead of the webhook.
3. **Create the Mini App:** BotFather → `/newapp` → choose your bot → set the URL to `MINIAPP_URL`.
   Then use `/setmenubutton` to open the Mini App from the chat menu.
   The Mini App button also appears in the bot main menu.
4. **Channels:**
   - Add the bot to each channel as an **administrator** with “Post messages” (and “Invite users” if needed).
   - Admin → **Channels** → Connect channel: use `@channel_username` or the numeric ID `-100…`.
   - Enable **Auto post** to publish new anime and episode announcements there.
   - Enable **Require subscription** to make it mandatory, then switch on **Mandatory subscription** in Settings.
   - Use **Verify bot rights** to confirm permissions through the Bot API.
5. **Superadmins:** put Telegram user IDs in `SUPERADMIN_IDS` to allow Telegram-based admin login.
6. **Analytics/referrals:** each user gets `https://t.me/<bot>?start=ref_<code>`.

### Video uploads through the bot (file_id storage)

Videos are added from Telegram only. The backend never downloads or re-uploads a video file.

1. Make sure your Telegram ID is in `SUPERADMIN_IDS` (or the user has `is_admin` in the database).
2. In the bot: `/admin` → **➕ Anime qo'shish**. Enter title, alternative title (`/skip`), description
   (`/skip`), year, rating, status and genres (`/skip` to finish). Add a poster or use `/skip`.
3. Press **📺 Qismlarni yuklash**, then send a video or forward it from another channel.
4. The bot reads `file_id`, `file_unique_id`, name, size, duration, dimensions and thumbnail, and saves one
   episode with the next number. Duplicate numbers are skipped and the next free number is used.
5. After each video press **➕ Yana qism qo'shish** or **✅ Yuklashni tugatish**.
6. **❌ Bekor qilish** pauses the process. Continue later from `/admin` → **⏸ Yuklash jarayonlari**.

Playback: a user opens **📺 Qismlar** in the bot or follows `https://t.me/<bot>?start=ep_<id>`; the bot sends
the video by its stored `file_id`. The Mini App shows a **Telegram** badge and opens this link. The `file_id`
is never sent to browsers or the public API.

### Video size limit

The bot accepts videos up to **2000 MB** (`VIDEO_MAX_MB=2000`, changeable). The 50 MB number in the Telegram
docs is the **upload** limit: a bot that posts file bytes can send only 50 MB. This bot never uploads the file.
It saves the Telegram `file_id` and later sends that same file again by `file_id`. Telegram's reference says
files sent this way have no size limit, and a user can send videos up to 2 GB (4 GB with Premium).

If Telegram still refuses a very large video as a video message, the bot sends the same `file_id` as a
document instead, so playback keeps working.

A Local Bot API server (`TELEGRAM_LOCAL_API_URL`) is optional and no longer needed for size. Use it only if
you want unlimited-size downloads. See [telegram-bot-api](https://github.com/tdlib/telegram-bot-api).

If Telegram protects the forwarded content (restricted forwarding/saving), the bot explains that the video
cannot be stored and asks for another file. If Telegram does not deliver a video, the bot says so instead of
failing silently.

### Credentials you must provide

| Variable | Where to get it | Required |
|---|---|---|
| `BOT_TOKEN` | @BotFather | yes for bot + posting + broadcasts + membership checks |
| `BOT_USERNAME` | @BotFather | yes (referral and Mini App links) |
| `SECRET_KEY` | `openssl rand -hex 32` | yes |
| `WEBHOOK_SECRET` | `openssl rand -hex 32` | yes |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | your choice | yes (first admin) |
| `SUPERADMIN_IDS` | Telegram IDs | optional |
| `DATABASE_URL`, `REDIS_URL` | your infrastructure | set by Docker Compose |

Nothing else is needed. There is no paid third-party API.

---

## 4. Features

### Bot
`/start` welcome + inline menu, search by name (FSM), catalog with pagination, genres, years, categories
(ongoing/completed/upcoming), anime cards with poster and metadata, favorites toggle and list, recently viewed,
profile with stats and leaderboard rank, referral link and share, notifications, subscription gate with
“Subscribe” and “Check subscription” buttons, ban check.

### Mini App
Home (featured carousel, continue watching, trending, new releases, genres, invite banner), catalog with genre/year/
status/sort filters and “load more”, search with live suggestions, anime details (poster, rating, synopsis, details,
episode list, favorite, share), genres grid, favorites, profile, friends & leaderboard, notifications.
Dark premium theme, mobile-first, skeleton loaders, empty states, animations, Telegram WebApp SDK
(`ready`, `expand`, haptics, Telegram share/open links).

### Admin
Dashboard (users, active, new, anime, episodes, favorites, views, channels, posts, 7-day signups chart, top anime),
anime CRUD with poster upload and genre selection, episodes CRUD + announce, genres CRUD, channels CRUD +
rights verification + posting history (publish now / delete), users search + ban/unban, broadcast (also writes to the
in-app inbox), platform settings, logs/errors.

### Channel automation
Auto-post on anime creation (when enabled) and episode announcements; immediate or scheduled posts; duplicate
protection per anime/channel; Telegram photo captions, buttons and share links; history and error capture.

### Referrals
Unique code per user, deep-link `?start=ref_<code>`, points for referrer and a small signup bonus, leaderboard,
self-referral block and a 25-per-day cap per referrer.

---

## 5. Security

- Telegram `initData` is validated server-side (HMAC-SHA256, auth date ≤ 24 h). Users cannot forge a login.
- The Mini App receives a signed, scoped token, not the bot token. No secret is shipped to the browser.
- Admin login: scrypt password hashes, scoped admin token, role checks (`superadmin` for settings).
- Rate limiting middleware (per IP per minute), input validation with Pydantic, safe SQL via ORM.
- Uploads: images only (JPEG/PNG/WEBP/GIF), size-limited, random names, served from `/uploads`.
- Bans are enforced on every authenticated request and inside the bot middleware.
- Exceptions are returned as generic 500s and written to `audit_logs`; `/api/admin/logs` shows them.
- Webhook path contains a secret; wrong secrets get 403.

Change `SECRET_KEY`, `WEBHOOK_SECRET`, database password and admin password before going live, and set
`DEV_AUTH=false`, `DEBUG=false`, `APP_ENV=production`.

---

## 6. Tests

```bash
cd backend
source .venv/bin/activate
pytest -q
```

The suite covers health, dev auth/profile, catalog filters and search, details/episodes, favorites, recent/home feed,
authorization failures, subscription status, referral flow, admin login/stats, anime+episode CRUD, genre/channel CRUD,
settings, logs, user ban/unban, webhook secret, and initData/token/password security unit tests.

Frontends are checked with `npm run build` (TypeScript + Vite production build).

---

## 7. API overview

Public/mobile (user token from `POST /api/auth/telegram` or `POST /api/auth/dev`):
`GET /api/home`, `GET /api/anime`, `GET /api/anime/{slug}`, `GET /api/anime/{slug}/episodes`, `GET /api/genres`,
`GET /api/filters`, `GET /api/search/suggest`, `GET/POST/DELETE /api/favorites…`, `GET /api/me/recent`,
`GET /api/me/stats`, `GET /api/notifications…`, `GET /api/me/referrals`, `GET /api/referrals/leaderboard`,
`GET/POST /api/subscription/status|check`, `GET /api/auth/me`.

Admin (`Authorization: Bearer <admin token>`): `POST /api/admin/auth/login`, `GET /api/admin/stats`,
`/api/admin/anime…`, `/api/admin/episodes…`, `/api/admin/genres…`, `/api/admin/upload`, `/api/admin/channels…`
(+ `/verify`), `/api/admin/posts…`, `/api/admin/users…` (+ `ban`/`unban`), `/api/admin/broadcasts`,
`/api/admin/settings`, `/api/admin/logs`.

Full interactive documentation: `/docs`.

---

## 8. How it was verified

- Backend test suite: **41 passed** (auth, catalog, favorites, referrals, admin CRUD, bot wiring/captions, security,
  Telegram file_id uploads, duplicates, media errors and a full dispatcher run of the admin upload flow with a mocked
  Telegram session: form → upload → pause → resume → finish → playback).
- Mini App and Admin: TypeScript production builds pass (`npm run build`).
- Mini App was opened in a browser and checked: home, catalog, search, details, favorites, profile, friends.
  Admin was checked: login, dashboard, anime list, anime editor, settings.
- Docker/Telegram flows need real credentials: bot token, public HTTPS webhook URL and a channel where the bot is
  admin. Those were not available in the build environment, so live bot/channel sending could not be executed here.
  That includes the new video upload flow: it was tested through the real handlers with a fake Telegram session, but
  not with a real bot token and a real video.

## 9. Troubleshooting

| Symptom | Fix |
|---|---|
| “Bot token is not configured” | set `BOT_TOKEN`, restart backend |
| Mini App shows “Continue as guest” only | `DEV_AUTH` is off and the app is not opened from Telegram; open it via the bot menu button |
| Membership check always passes | bot is not admin in the channel, or `BOT_TOKEN` missing → check logs and use “Verify bot rights” |
| Posts fail with `chat not found` | wrong chat ID/username, or bot not a channel member |
| Webhook not set | `BACKEND_URL` must be public HTTPS; check `/api/bot/info`, call `POST /api/bot/setup` |
| Broadcast skipped | `BOT_TOKEN` missing; users who blocked the bot count as failed |
| 401 in admin after restart | `SECRET_KEY` changed → sign in again |
| Bot says the video is too large | cloud Bot API limit is ~50 MB; use a smaller file or a Local Bot API server (`TELEGRAM_LOCAL_API_URL`) |
| Bot cannot store a forwarded video | the content is protected/restricted; send the original file from the admin account |
| Upload process lost after a bot restart | `/admin` → **⏸ Yuklash jarayonlari** resumes it (sessions are stored in the database) |

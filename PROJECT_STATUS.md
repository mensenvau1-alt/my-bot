# PROJECT STATUS — AniVerse

Last updated: 2026-12-12
Scope: existing AniVerse platform (backend, bot, Mini App, admin). This file tracks the gap analysis against
the original brief and the staged work plan. Update it after every stage.

## 0. Snapshot

| Area | State |
|---|---|
| Backend API | Running, 50 automated tests pass (SQLite) |
| Telegram bot | Code complete, **never run against Telegram** (no token) |
| Mini App | Builds, checked manually in a browser (not inside Telegram) |
| Admin dashboard | Builds, checked manually in a browser |
| Database | Alembic migrations `0001_initial` + `0002_telegram_video` + `0003_language_system`; dev SQLite at head; PostgreSQL untested |
| Language system | Uzbek (default), Russian, English in the Mini App, bot and admin. Tracks are translated; dubbing language is a separate field |
| Docker | Compose files present, **never built** (Docker not available in this environment) |
| Redis | Configured, **cache module not used by any endpoint** |
| CI | None |

Verification legend: **PASS** = exercised by automated test or real browser interaction in this environment.
**CODE** = code exists and is reachable, but only static review. **GAP** = missing or not working.
**CRED** = needs Telegram credentials / channel rights to test.

---

## 1. Requirement-by-requirement analysis

### 1.1 Telegram bot

| Requirement | Status | Evidence / notes |
|---|---|---|
| `/start` + beautiful welcome | PASS (code) | Handler exists; welcome text tested indirectly. Not run live (CRED). |
| Inline keyboards | PASS (code) | Menu, list, subscribe, anime keyboards; keyboard test exists. |
| Search by name | PASS (code) | FSM search; no live test. |
| Search by genre | PASS (code) | Genre buttons → filtered pages. |
| Search by year | PASS (code) | Year grid. |
| Search by category | PASS (code) | Status (ongoing/completed/upcoming). |
| Anime info (title, description, poster, genres, rating, year, status) | PASS (code) | Photo + caption; caption rendering unit-tested. |
| Catalog with pagination | PASS (code) | 5 per page, prev/next. |
| Favorites | PASS (code) | Toggle + paginated list. |
| Recently viewed | PASS (code) | Last 10 unique. |
| User profile | PASS (code) | Points, rank, favorites, invites. |
| User statistics | PASS (code) | Same screen. |
| Referral system | PASS (code) | `?start=ref_`, points, share. |
| Share anime with friends | PASS (code) | Telegram share URL. |
| Notifications about new anime/episodes | **PARTIAL** | In-app inbox only. The bot never messages users about new anime or episodes (no DM). |
| Number of episodes / language / subtitles | PARTIAL | Episode count and language shown; subtitles are not shown in the bot card. |
| Maintenance / notifications settings respected | **GAP** | `maintenance_mode` and `notifications_enabled` are stored but never read by handlers. |

### 1.2 Telegram Mini App

| Requirement | Status | Evidence / notes |
|---|---|---|
| Home | PASS | Browser-checked. |
| Catalog | PASS | Browser-checked (filters, load more). |
| Search | PASS | Browser-checked (suggestions + results). |
| Anime details | PASS | Browser-checked; episodes list. |
| Genre categories | PASS | `/genres` + catalog filter. Not in bottom nav (discoverability only). |
| Favorites | PASS | Browser-checked add/remove/persist. |
| Profile | PASS | Browser-checked. |
| Friends & referrals | PASS | Page present; leaderboard API tested. |
| Notifications | PASS | Browser-checked, mark all read. |
| Dark premium design, animations, responsive | PASS | Mobile screenshots reviewed. |
| Loading / empty states | PASS | Skeletons + empty components. |
| Telegram WebApp SDK | PASS (code) | `ready`, `expand`, haptics, share/open link. Not run inside Telegram (CRED). |
| Server-side initData validation | PASS | HMAC tests (valid, tampered, expired, wrong token, missing hash). |
| Mandatory-subscription gate in the app | **GAP** | API `GET/POST /api/subscription/*` exists, but no screen uses it. |
| Session recovery after token expiry | **PARTIAL** | On 401 the token is cleared, but the app shows the guest screen until a reload. |

### 1.3 Admin dashboard

| Requirement | Status | Evidence / notes |
|---|---|---|
| Dashboard statistics (users, active, new, anime, episodes) | PASS | API test + browser check. |
| Anime add/edit/delete | PASS | API test + browser check. |
| Episode add/edit/delete | PASS | API test (add, duplicate conflict); UI present. |
| Poster upload | PARTIAL | Works by content-type, but image bytes are not verified or re-encoded. |
| Genre management | PASS | API test + page. |
| User management, ban/unban | PASS | API test. |
| Broadcast messages | PARTIAL | Sends via bot + inbox; ignores `notifications_enabled`; Telegram sending untested (CRED). |
| Mandatory-subscription channels | PASS | Channel flags + settings toggle. Live check untested (CRED). |
| Referral settings | PASS | API test. |
| Bot settings | PARTIAL | Only welcome text + maintenance flag; flag has no effect. |
| Logs and errors | PASS | API test + page. |
| Only authorized admins | PASS | Role checks tested (401 without token, superadmin for settings). |

### 1.4 Channel automation

| Requirement | Status | Evidence / notes |
|---|---|---|
| Multiple channels, add/remove | PASS | API test. |
| Per-channel configuration | PASS | Auto-post, mandatory, active, link. |
| Auto-publish new anime | PASS (code) | On create with `auto_post`. |
| Formatted post (image, caption, buttons, links) | PASS | Caption rendering + escaping unit-tested. |
| Scheduled publishing | PARTIAL | Scheduler + endpoints + admin UI exist; **sending never executed** (CRED). |
| Automatic episode announcements | PARTIAL | Works, but pressing “Announce” twice creates duplicate channel posts. `Episode.announced` is never set. |
| Posting history | PASS | Page + API. |
| Duplicate prevention | PARTIAL | Application check only; no DB constraint, so two concurrent requests can duplicate. |
| Edit/delete scheduled posts | PARTIAL | Reschedule + delete exist; post content cannot be edited (it is rendered from the anime). |
| Bot must be channel admin | CODE | “Verify bot rights” endpoint/UI; not tested with a real channel (CRED). |

### 1.5 Mandatory subscription

| Requirement | Status | Evidence / notes |
|---|---|---|
| Connect multiple required channels | PASS | Shared channel table. |
| Add/remove channels | PASS | CRUD tested. |
| Users must subscribe | PASS (code) | Bot middleware gate; not run live (CRED). |
| Subscribe button per channel | PASS (code) | Inline keyboard. |
| Check subscription button | PASS (code) | `check_sub` callback. |
| Verify membership via Bot API | PASS | `getChatMember`; no live test (CRED). |
| Unlock after verification | PASS | `is_verified` flag + handler. |
| Enable/disable globally | PASS | Settings API test. |
| Re-check after leaving a channel | **GAP** | Verified users are not re-checked, so leaving a channel does not re-lock access. |
| Failure alerting (bot not admin) | **GAP** | A failed `getChatMember` blocks users silently; no admin warning. |

### 1.6 Anime management

All requested fields exist in the model and the admin form: ID, title, alternative title, description, poster,
cover, genres, year, rating, episode count, status, language, subtitle languages. Episodes support numbers, titles,
links, thumbnails, duration, air date, publication. Legal-source note and field exist. Admin can add episodes.

| Gap | Notes |
|---|---|
| Season/age tags beyond `age_rating` | Not required by brief; no gap. |
| Bulk actions | Not required. |

### 1.7 Friends and referrals

| Requirement | Status | Notes |
|---|---|---|
| Unique referral link | PASS | API test. |
| Invite through Telegram | PASS (code) | Share link. |
| Track invited users | PASS | Referral list test. |
| Statistics | PASS | Profile stats + leaderboard. |
| Configurable points | PASS | Settings test. |
| Leaderboard | PASS | API test + page. |
| Prevent fake referrals / abuse | PARTIAL | Self-referral block, 25/day cap. No check that the invited account is not banned or a duplicate device. |

### 1.8 Architecture / operations

| Requirement | Status | Notes |
|---|---|---|
| FastAPI, aiogram 3, React, TS, Tailwind, PostgreSQL, SQLAlchemy, Redis, scheduler, REST | PASS | APScheduler is used instead of Celery (documented as an equivalent). |
| Redis actually used | **GAP** | `cache.py` is unused. |
| Docker + Compose | PARTIAL | Files exist, never built/run. |
| Migrations | PASS | One initial migration; future model changes need new revisions. |
| `.env.example`, README, tests | PASS | 31 tests. |
| Frontend tests / CI | **GAP** | No UI tests, no CI workflow. |

### 1.9 Security

| Requirement | Status | Notes |
|---|---|---|
| Telegram auth validation | PASS | Tests. |
| Secrets in env | PASS | Bot token never returned to clients. |
| Role-based admin | PASS | Tests. |
| Input validation | PARTIAL | Some endpoints accept loose `dict` bodies (`/posts/{id}/reschedule`, `/users/{id}/ban`, `/anime/{id}/publish`). |
| Rate limiting | PARTIAL | In-memory only; **also applies to the Telegram webhook**, which can drop updates under load. |
| Secure DB access | PASS | ORM, parameterized. |
| Unauthorized API protection | PASS | Tests. |
| Secure uploads | PARTIAL | Type/size checked, but file content is not verified (fake `.jpg` accepted) and names are random (good). |
| Logging and error handling | PASS | Global handler + audit log. |
| No secrets in frontend | PASS | Only scoped tokens. |
| CORS | PARTIAL | `allow_origins=["*"]` is hard-coded; should come from env. |
| Token revocation / logout | GAP | Stateless 12 h tokens, no revoke list. Acceptable for this scale, document it. |

---

## 2. Checklist

### 2.1 Fully implemented (code + test or browser proof)

- Bot: start/menu, search (name/genre/year/category), catalog pagination, anime cards, favorites, recent,
  profile/stats, referral + share, subscription gate, ban gate.
- Mini App: all 9 pages, Telegram SDK bootstrap, initData login, skeletons, empty states, responsive dark UI.
- Admin: login/roles, dashboard stats, anime CRUD, episode CRUD, genres, channels (flags/verify/history/
  reschedule/delete), users ban/unban, broadcasts (dispatch + inbox), settings, logs.
- Platform: migrations, seed data, `.env.example`, Docker files, README, 31 tests.

### 2.2 Partially implemented (interface exists, behaviour incomplete)

| # | Item | What is missing |
|---|---|---|
| P1 | Bot notifications | No Telegram DM for new anime/episodes; inbox only. |
| P2 | Settings enforcement | `notifications_enabled` and `maintenance_mode` never read. |
| P3 | Episode announcements | Duplicate announcements; `announced` flag unused. |
| P4 | Mini App subscription gate | APIs unused by UI. |
| P5 | Post editing | Only reschedule/delete, no caption edit. |
| P6 | Redis | Cache module not wired. |
| P7 | Uploads | No real image validation/re-encode. |
| P8 | Input validation | Loose dict bodies on 3 endpoints. |
| P9 | Rate limiting | Global (hits webhook), in-memory only. |
| P10 | CORS | Wildcard hard-coded. |
| P11 | Re-verification | Users stay verified after leaving channels. |

### 2.3 Missing

- Mini App subscription gate screen.
- Bot DM notifications (new anime / new episode) with opt-out.
- Admin broadcast respects notification switch.
- Episode-announcement de-duplication (DB-level protection for channel posts).
- Cache use and invalidation.
- Image content validation.
- CI workflow, frontend tests.
- Admin warning when channel membership checks fail.

### 2.4 Requires external credentials or infrastructure (cannot finish verification here)

| Item | Needed |
|---|---|
| Anything that sends via Telegram (posts, announcements, broadcasts, DMs) | `BOT_TOKEN` |
| Webhook registration | public HTTPS `BACKEND_URL` + `WEBHOOK_SECRET` |
| Channel auto-post, verify rights, mandatory subscription | bot added as channel admin |
| Mini App inside Telegram, initData login | BotFather Mini App + HTTPS `MINIAPP_URL` |
| PostgreSQL specifics | PostgreSQL instance (Docker/Compose) |
| Redis cache | Redis instance |
| Docker build/run | Docker Engine |

### 2.5 Not tested at all

- Telegram API calls: `sendPhoto`, `sendMessage`, `getChat`, `getChatMember`, `deleteMessage`, `setWebhook`.
- Scheduler publishing due posts (needs bot token).
- Bot handlers with real update objects (only static wiring/caption tests).
- PostgreSQL behaviour and Alembic on an empty Postgres database.
- Redis connectivity.
- Docker Compose build and service startup.
- Upload endpoint with real multipart requests.
- Token expiry / 401 recovery flow in the Mini App.
- Frontend at a real Telegram viewport (safe areas) inside Telegram.

---

## 3. Staged work plan (next)

Each stage: implement → update this file → run `pytest` and both `npm run build`.

### Stage 1 — Correctness of existing features
1. Enforce `notifications_enabled` in notification creation and broadcast sending.
2. Enforce `maintenance_mode` in the bot and Mini App API (clear message, admin bypass).
3. De-duplicate episode announcements (use `Episode.announced`, skip if an announcement post is pending/sent).
4. Add DB uniqueness guard for channel posts (anime/episode + channel + kind) via migration.

Acceptance: new tests for all four; no regression in existing 31 tests.

### Stage 2 — Real notifications
1. DM users who favorited an anime when a new episode is published (respect settings, ban, notifications switch).
2. Optional admin checkbox “Notify users in Telegram” when creating an anime; background job with rate limiting.
3. Per-user notification toggle in Mini App profile + bot notification command toggle.
4. Track delivery failures in the audit log.

Acceptance: mocked-telegram tests for DM dispatch, opt-out, banned users, and failures.

### Stage 3 — Mini App subscription gate + session recovery
1. Gate screen with channel list, “Subscribe”, “Check” using existing endpoints; route guard for app pages.
2. Re-auth handling on 401 (retry via initData before showing guest screen).
3. Show subscription status in profile.

Acceptance: build + manual browser check with a temporary required channel (bot absent → shows blocked state without
crashing).

### Stage 4 — Cache and rate limiting
1. Use Redis cache for `/api/home`, `/api/genres`, `/api/filters` with invalidation on admin writes.
2. Rate limiter: skip `/api/bot/webhook/*`, optional Redis counters, bounded memory map.
3. Document cache keys and TTLs.

Acceptance: tests for cache hit/invalidate with fake timestamps; webhook not rate-limited.

### Stage 5 — Security and input hardening
1. Image verification with Pillow (real format check + re-encode to WebP/JPEG, strip metadata).
2. Typed schemas for reschedule, ban reason and publish payloads.
3. CORS origins from `CORS_ORIGINS` env.
4. Channel-check failure logging + admin-visible warning count in dashboard.

Acceptance: upload tests (valid image, fake extension, too large), validation tests, CORS test.

### Stage 6 — Ops and documentation
1. GitHub Actions workflow: backend tests + both frontend builds.
2. Frontend smoke test (Vitest) for the API client and one page render.
3. If Docker is available: `docker compose build` + startup smoke.
4. Final PROJECT_STATUS update and README review.

Acceptance: CI file present, frontend test passes, docs current.

---

## 4. Stage log

### Executed: multilingual language system (requested feature)

Status: **implemented**. Interface languages: Uzbek (default), Russian, English.

| Requirement | Implementation | Evidence |
|---|---|---|
| Language selector in Mini App profile/settings | `LanguagePicker` in `frontend/src/lib/i18n.tsx`, shown on the Profile page | Build passes; not viewed in a browser |
| Language choice on the first bot open | `/start` sends the language keyboard when `users.language` is still empty, then the welcome in that language | Code review; keyboard unit test |
| Language choice in bot settings | “🌐 Language” button in the main menu and profile, `/language` command; `langset:*` keeps the menu open | Code review; keyboard unit test |
| All bot texts translated | `backend/app/i18n.py` (`t(lang, key)`); handlers, keyboards, playback, middleware use it | 50 tests pass; unknown key falls back to Uzbek |
| Language saved per user | `users.language` column; `PUT /api/me/language` | Test: saved value comes back from `GET /api/auth/me`; live API returned `ru` |
| Language remembered on return | Mini App reads `profile.user.language` (server) and `localStorage`; bot reads `db_user.language` | Code review + API test |
| Uzbek is the default | `DEFAULT_LANGUAGE = "uz"`, `normalize_language()` fallback, migration default `uz` | Test `normalize_language("fr") == "uz"` |
| Admin panel in three languages | `admin/src/lib/i18n.tsx` + UZ/RU/EN switch in the header and on the login page; every page uses `t()` | Admin build passes; not viewed in a browser |
| Dubbing language separate from interface language | `anime.dubbing_languages` (JSON list) vs `users.language`; `anime.language` stays the original audio | API test |
| Admin selects anime language | Editor: original audio select + dubbing buttons for Uzbek / Russian / Japanese / English | API test sets `["ru", "en"]` |
| Users filter by dubbing language | `GET /api/anime?dubbing=uz` + “All dubbing” select in the Mini App catalog; `/api/filters` returns the used codes | Test + live API: `dubbing=uz` → 6 titles, `dubbing=ja` → 0 |
| Real translation system, no duplicated hardcoded text | One dictionary per surface, `t(key, vars)` with `{name}` placeholders; English is the key fallback in the web apps | Code review |
| Existing features preserved | No table dropped; `0003_language_system` only adds columns and backfills `dubbing_languages = ["uz"]`; bot upload flow untouched | 50 tests pass (9 new); dev DB at `0003_language_system` |

Checks run:

- `pytest -q` → **50 passed** (new file `tests/test_language_system.py`).
- `npm run build` in `frontend/` and `admin/` → both pass.
- `alembic upgrade head` → `0003_language_system`; dev DB has `users.language`, `anime.dubbing_languages`,
  every existing anime backfilled to `["uz"]`.
- Live API on `:8000`: `PUT /api/me/language {"language":"ru"}` → `{"language":"ru"}`; `GET /api/auth/me`
  returns `language: "ru"`; `GET /api/filters` → `dubbing_languages: ["uz"]`.

Not verified:

- The three languages were not looked at in a real browser, and the bot was not run against Telegram
  (`BOT_TOKEN` is missing).
- The bot admin wizard inside `app/bot/admin_flow.py` still uses its original texts (it is an admin-only flow).

### Executed: Telegram video upload by `file_id` (requested feature)

Status: **implemented and tested through the real bot handlers with a fake Telegram session**. Live Telegram
testing was not possible: `BOT_TOKEN` is not configured in this environment and no real video/channel was
available. Docker was also not available.

What was built:

| Requirement | Implementation | Evidence |
|---|---|---|
| Admin adds anime from the bot | `/admin` → “Anime qo'shish”; FSM form: title, alt title, description, year, rating, status, genres, poster | Dispatcher test creates an anime |
| Then “Qismlarni yuklash” | Upload starts automatically after the anime is created; existing anime can be chosen from the admin list | Test reaches the upload prompt |
| Send or forward a video; bot reads metadata | `extract_media` reads `file_id`, `file_unique_id`, name, MIME, size, duration, width, height, thumbnail | Unit tests for video, document, wrong type, oversize, protected content |
| Store by `file_id`, never re-upload | Episode stores `storage=telegram` + metadata; no download call in the upload path (poster only for anime) | Test asserts DB row and no video download |
| Link video to anime + episode number | `save_telegram_episode` writes the episode under the anime | Test checks anime_id and number |
| Sequential numbers 1, 2, 3 | `next_number` from the number of existing episodes; session keeps the next number | Test uploads episodes 1 and 2 |
| Duplicate number warning | `save_telegram_episode` skips taken numbers, returns the next free one and reports it in the reply | Unit test |
| “Yana qism qo'shish” / “Yuklashni tugatish” | Post-upload keyboard with both buttons + number change + cancel | Test uses finish; buttons present in keyboard |
| Playback by stored `file_id` | `send_video` / `send_document` with the stored id; deep link `?start=ep_<id>` | Test asserts `SendVideo` carries `FILE_ID_INT_1` |
| Clear errors | Uzbek messages for no video, wrong format, oversize (> `VIDEO_MAX_MB`), protected/restricted content, Telegram send failure | Unit tests |
| Cancel and resume | `upload_sessions` table (`active`/`paused`/`finished`); resume from admin menu or `/admin` → “Yuklash jarayonlari” | Test pauses, resumes, uploads and finishes |
| Mini App / admin not broken | Episode JSON adds `storage`, `has_telegram_video`, `telegram_link`; Mini App shows a Telegram badge and opens the deep link; admin episode list marks Telegram videos | API smoke test; both frontend builds pass |
| `file_id` stays private | Raw `file_id` is not exposed in the public API; only the deep link is | API smoke test shows no `telegram_file_id` key |

Size limit (updated after a user question):

- The 50 MB figure in the Telegram docs is the **upload** limit. The bot uploads nothing: it stores the
  Telegram `file_id` and replays it. Telegram's reference says files sent by `file_id` have no size limit,
  and users can send videos up to 2 GB (4 GB with Premium).
- So `VIDEO_MAX_MB` now defaults to **2000**, and `video_limit_mb` is capped at 2000 in every setup.
- Playback falls back from `sendVideo` to `sendDocument` with the same `file_id` when a very large video
  is refused as a video message.
- A Local Bot API server (`TELEGRAM_LOCAL_API_URL`) is now optional and not needed for size.

Checks run:

- `pytest -q` → **41 passed**. Includes the new end-to-end dispatcher test
  (`tests/test_admin_bot_flow.py`): `/admin` → form → upload → duplicate-safe numbering → pause → resume →
  finish → playback.
- `alembic upgrade head` on a fresh SQLite database → reaches `0002_telegram_video`; dev DB stamped at head.
- `GET /api/anime/hollow-requiem` → episode objects contain `storage`, `has_telegram_video`, `telegram_link`;
  no `telegram_file_id`.
- `npm run build` in `frontend/` and `admin/` → both pass.

Not verified (needs the user):

- Real bot with a real `BOT_TOKEN`: `/admin` menu, sending a real video, forwarding from a channel, playback in
  Telegram, and protected-content behaviour.
- Whether the real file is above 50 MB and therefore needs the Local Bot API server.
- Docker build.

### Previous plan (Stages 1–6)

No stages from the earlier gap analysis have been executed yet. The video upload feature was added first
because the user requested it.

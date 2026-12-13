# Railway deployment — AniVerse

Railway runs three services from this repository and one PostgreSQL database:

| Service | Root directory | What it runs |
|---|---|---|
| `api` | `backend` | FastAPI + Alembic migrations + Telegram webhook |
| `miniapp` | `frontend` | Built Mini App behind nginx |
| `admin` | `admin` | Built admin panel behind nginx |

The bot does not need its own service. The API sets the Telegram webhook on start, because Railway gives the API a public HTTPS domain.

## 1. Push the code

Railway deploys from GitHub. Push this branch to `mensenvau1-alt/my-bot` (`main`).

## 2. Create the project

1. Railway → **New Project** → **Deploy from GitHub repo** → `my-bot`.
2. Add a database: **New** → **Database** → **Add PostgreSQL**.

## 3. Service `api`

Settings:

- **Root Directory**: leave it empty. The root `Dockerfile` and `railway.json` build the API.
- **Watch Paths**: `backend/**`, `Dockerfile`, `railway.json`
- **Networking**: **Generate Domain** (HTTPS).

(You can also set **Root Directory** to `backend`; that folder has its own `railway.json`.)

Variables:

```
APP_ENV=production
DEBUG=false
DEV_AUTH=false
PORT=8000
SECRET_KEY=<long random string>
BOT_TOKEN=<BotFather token>
BOT_USERNAME=AniVerse_dubbing_bot
BOT_POLLING=false
WEBHOOK_SECRET=<long random string>
SUPERADMIN_IDS=9075046889
ADMIN_EMAIL=<admin email>
ADMIN_PASSWORD=<strong password>
DATABASE_URL=${{Postgres.DATABASE_URL}}
UPLOAD_DIR=/app/uploads
BACKEND_URL=https://<api domain from Railway>
MINIAPP_URL=https://<miniapp domain from step 4>
ADMIN_URL=https://<admin domain from step 5>
```

`DATABASE_URL` from the Postgres plugin starts with `postgres://`. The app converts it to the async driver itself.

Add a **Volume** mounted at `/app/uploads`, otherwise uploaded posters are lost on every deploy.

`BOT_POLLING` must stay `false`. Do not run a second bot process: Telegram allows one consumer per token.

## 4. Service `miniapp`

- **Root Directory**: `frontend`
- **Watch Paths**: `frontend/**`
- **Networking**: Generate Domain (HTTPS).
- Variables:

```
BACKEND_ORIGIN=http://${{api.RAILWAY_PRIVATE_DOMAIN}}:8000
```

`PORT` is injected by Railway. nginx listens on it and proxies `/api/` and `/uploads/` to the API over the private network.

After the domain exists, put it into `MINIAPP_URL` on the `api` service.

## 5. Service `admin`

- **Root Directory**: `admin`
- **Watch Paths**: `admin/**`
- **Networking**: Generate Domain (HTTPS).
- Variables:

```
BACKEND_ORIGIN=http://${{api.RAILWAY_PRIVATE_DOMAIN}}:8000
```

After the domain exists, put it into `ADMIN_URL` on the `api` service.

## 6. Telegram

1. BotFather → `/setmenubutton` (or `/newapp`) → `@AniVerse_dubbing_bot` → button text `AniVerse` → Mini App URL = the `miniapp` domain.
2. Restart the `api` service after `BACKEND_URL`, `MINIAPP_URL` and `ADMIN_URL` are set. The webhook is registered on start:

   `https://<api domain>/api/bot/webhook/<WEBHOOK_SECRET>`

3. Open the bot, press `/start`. The language picker must appear on the first open.

## 7. Checks

- `https://<api domain>/health` → `{"status":"ok",...,"bot_configured":true}`
- `https://<miniapp domain>/` → Mini App opens in a browser.
- `https://<admin domain>/` → admin login page opens.
- Bot `/start` answers, and the Mini App opens inside Telegram.

## Common build error

`Build > Build image: Railpack failed to prepare the build` means Railway used the Railpack builder instead of Docker.
The repository root now has a `Dockerfile` and a `railway.json`, so a service with an empty Root Directory
builds the API. If the old deploy still fails, check:

- **Settings → Build → Builder** = `Dockerfile`.
- **Settings → Source → Root Directory** is empty for the API service.
- The `miniapp` and `admin` services must set Root Directory to `frontend` and `admin`.

Then press **Redeploy**.

## Notes

- The old polling start (`python -m app.bot.worker`) is for local development only.
- If the bot answers nothing, look at the `api` logs for `Webhook set to ...` or a Telegram error.
- A local `.env` file is not used in production. Only service variables are.

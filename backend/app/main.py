"""FastAPI application entry point."""
from __future__ import annotations

import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import routes_admin, routes_auth, routes_bot, routes_catalog, routes_me
from app.core.config import settings
from app.core.logging import get_logger, setup_logging
from app.db.session import SessionLocal, init_db
from app.services import telegram
from app.services.settings import ensure_defaults

setup_logging()
log = get_logger("app")

RATE_BUCKETS: dict[str, list[float]] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    Path(settings.upload_dir, "posters").mkdir(parents=True, exist_ok=True)
    await init_db()
    async with SessionLocal() as session:
        await ensure_defaults(session)
    try:
        from app.db.seed import seed_data

        async with SessionLocal() as session:
            await seed_data(session)
    except Exception:  # noqa: BLE001
        log.exception("Seeding failed")

    if settings.bot_token and not settings.bot_polling:
        try:
            await telegram.set_webhook()
        except Exception:  # noqa: BLE001
            log.exception("Could not set Telegram webhook")

    if settings.bot_token:
        try:
            await telegram.set_menu_button()
        except Exception:  # noqa: BLE001
            log.exception("Could not set the Telegram menu button")

    if settings.app_env.lower() not in {"test", "testing"}:
        from app.tasks.scheduler import start_scheduler, stop_scheduler

        start_scheduler()
        app.state.stop_scheduler = stop_scheduler

    log.info("%s API started (env=%s)", settings.app_name, settings.app_env)
    yield
    if hasattr(app.state, "stop_scheduler"):
        app.state.stop_scheduler()


app = FastAPI(
    title=f"{settings.app_name} API",
    description="Anime Telegram Platform: Mini App, bot and admin API.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_and_rate_limit(request: Request, call_next):
    client = request.client.host if request.client else "unknown"
    now = time.time()
    bucket = RATE_BUCKETS.setdefault(client, [])
    while bucket and now - bucket[0] > 60:
        bucket.pop(0)
    if len(bucket) >= settings.rate_limit_per_minute:
        return JSONResponse({"detail": "Too many requests. Slow down."}, status_code=429)
    bucket.append(now)

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "ALLOWALL"  # Mini App is embedded in Telegram
    response.headers["Referrer-Policy"] = "same-origin"
    return response


@app.exception_handler(Exception)
async def unhandled_exception(request: Request, exc: Exception):
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    try:
        from app.services.logging import write_log

        async with SessionLocal() as session:
            await write_log(session, "error", "api", f"{request.method} {request.url.path}: {exc}")
    except Exception:  # noqa: BLE001
        pass
    return JSONResponse({"detail": "Internal server error"}, status_code=500)


app.include_router(routes_auth.router)
app.include_router(routes_catalog.router)
app.include_router(routes_me.router)
app.include_router(routes_admin.public_router)
app.include_router(routes_admin.router)
app.include_router(routes_bot.router)

Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")


@app.get("/health")
async def health():
    return {"status": "ok", "app": settings.app_name, "bot_configured": telegram.is_configured()}


@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "docs": "/docs",
        "health": "/health",
        "miniapp": settings.miniapp_url,
        "admin": settings.admin_url,
    }

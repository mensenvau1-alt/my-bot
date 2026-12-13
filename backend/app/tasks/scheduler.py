"""Background scheduler: publish due channel posts."""
from __future__ import annotations

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.services import posting, telegram

log = get_logger(__name__)
scheduler = AsyncIOScheduler(timezone="UTC")


async def publish_due_posts() -> None:
    if not telegram.is_configured():
        return
    async with SessionLocal() as session:
        try:
            count = await posting.publish_due(session)
            if count:
                log.info("Published %s scheduled channel posts", count)
        except Exception:  # noqa: BLE001
            log.exception("Scheduled publishing failed")


def start_scheduler() -> None:
    if scheduler.running:
        return
    scheduler.add_job(
        publish_due_posts,
        trigger=IntervalTrigger(seconds=30),
        id="publish_due_posts",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    log.info("Scheduler started (channel posts every 30s)")


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)

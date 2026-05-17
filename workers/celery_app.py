from celery import Celery
from celery.schedules import crontab
from core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "job_apply",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)
celery_app.conf.timezone = "UTC"
celery_app.conf.beat_schedule = {
    "reset-daily-limits-midnight": {
        "task": "workers.celery_app.reset_daily_limits",
        "schedule": crontab(hour=0, minute=0),
    },
    "retry-failed-every-2h": {
        "task": "workers.celery_app.retry_failed_applications",
        "schedule": crontab(hour="*/2"),
    },
}


@celery_app.task(name="workers.celery_app.reset_daily_limits")
def reset_daily_limits():
    import asyncio
    from core.database import AsyncSessionLocal
    from sqlalchemy import update
    from models.user import User

    async def _reset():
        async with AsyncSessionLocal() as session:
            await session.execute(update(User).values(daily_apply_count=0))
            await session.commit()

    asyncio.run(_reset())
    print("✅ Daily apply counts reset")


@celery_app.task(name="workers.celery_app.retry_failed_applications", bind=True, max_retries=2)
def retry_failed_applications(self):
    import asyncio
    import logging
    logger = logging.getLogger(__name__)

    async def _retry():
        from core.database import AsyncSessionLocal
        from sqlalchemy import select
        from models.application import Application
        from datetime import datetime, timedelta

        async with AsyncSessionLocal() as session:
            cutoff = datetime.utcnow() - timedelta(hours=24)
            result = await session.execute(
                select(Application)
                .where(Application.status == "failed")
                .where(Application.created_at >= cutoff)
            )
            failed = result.scalars().all()
            logger.info(f"Found {len(failed)} failed applications to retry")

    asyncio.run(_retry())

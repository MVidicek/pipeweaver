"""Cron-based pipeline scheduling using APScheduler."""

from __future__ import annotations

import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select

from app.db import async_session_factory
from app.models.pipeline import Pipeline

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None


def get_scheduler() -> AsyncIOScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = AsyncIOScheduler()
    return _scheduler


async def _run_pipeline_job(pipeline_id: str) -> None:
    """Job callback: execute a pipeline in a fresh session."""
    from app.core.engine import PipelineEngine

    logger.info("Scheduled execution of pipeline %s", pipeline_id)
    async with async_session_factory() as session:
        engine = PipelineEngine(session)
        try:
            await engine.execute(pipeline_id)
        except Exception:
            logger.exception("Scheduled run of pipeline %s failed", pipeline_id)


def schedule_pipeline(pipeline_id: str, cron_expression: str) -> None:
    """Add or update a cron job for a pipeline.

    cron_expression format: "minute hour day_of_month month day_of_week"
    Example: "0 */6 * * *" = every 6 hours
    """
    scheduler = get_scheduler()
    job_id = f"pipeline_{pipeline_id}"

    # Remove existing job if any
    existing = scheduler.get_job(job_id)
    if existing:
        scheduler.remove_job(job_id)

    parts = cron_expression.strip().split()
    if len(parts) != 5:
        raise ValueError(
            f"Invalid cron expression '{cron_expression}': expected 5 fields"
        )

    trigger = CronTrigger(
        minute=parts[0],
        hour=parts[1],
        day=parts[2],
        month=parts[3],
        day_of_week=parts[4],
    )

    scheduler.add_job(
        _run_pipeline_job,
        trigger=trigger,
        id=job_id,
        args=[pipeline_id],
        replace_existing=True,
        name=f"Pipeline {pipeline_id}",
    )
    logger.info("Scheduled pipeline %s with cron '%s'", pipeline_id, cron_expression)


def unschedule_pipeline(pipeline_id: str) -> None:
    """Remove the cron job for a pipeline."""
    scheduler = get_scheduler()
    job_id = f"pipeline_{pipeline_id}"
    existing = scheduler.get_job(job_id)
    if existing:
        scheduler.remove_job(job_id)
        logger.info("Unscheduled pipeline %s", pipeline_id)


async def load_all_schedules() -> None:
    """Load schedules for all active pipelines from the database."""
    async with async_session_factory() as session:
        stmt = select(Pipeline).where(
            Pipeline.is_active.is_(True),
            Pipeline.schedule.isnot(None),
        )
        result = await session.execute(stmt)
        pipelines = result.scalars().all()

        for pipeline in pipelines:
            try:
                schedule_pipeline(pipeline.id, pipeline.schedule)
            except Exception:
                logger.exception(
                    "Failed to schedule pipeline %s (%s)",
                    pipeline.id,
                    pipeline.name,
                )


def start_scheduler() -> None:
    """Start the APScheduler instance."""
    scheduler = get_scheduler()
    if not scheduler.running:
        scheduler.start()
        logger.info("Scheduler started")


def shutdown_scheduler() -> None:
    """Shut down the scheduler."""
    scheduler = get_scheduler()
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler shut down")

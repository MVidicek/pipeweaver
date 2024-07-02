"""Pipeline run endpoints: trigger, list, cancel, SSE stream."""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sse_starlette.sse import EventSourceResponse

from app.core.engine import PipelineEngine, get_event_queue
from app.db import async_session_factory, get_session
from app.models.pipeline import Pipeline
from app.models.run import PipelineRun, PipelineRunResponse, RunStatus

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/runs", tags=["runs"])

# Track background execution tasks so they aren't garbage-collected
_background_tasks: set[asyncio.Task] = set()


@router.post("", status_code=201)
async def trigger_run(
    pipeline_id: str = Query(..., description="Pipeline ID to run"),
    session: AsyncSession = Depends(get_session),
):
    """Trigger a pipeline execution."""
    stmt = select(Pipeline).where(Pipeline.id == pipeline_id)
    result = await session.execute(stmt)
    pipeline = result.scalar_one_or_none()
    if pipeline is None:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    # Run in background task with proper lifecycle tracking
    async def _run():
        async with async_session_factory() as run_session:
            engine = PipelineEngine(run_session)
            await engine.execute(pipeline_id)

    task = asyncio.create_task(_run())
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)

    return {"message": "Pipeline execution started", "pipeline_id": pipeline_id}


@router.get("", response_model=list[PipelineRunResponse])
async def list_runs(
    pipeline_id: str | None = Query(None),
    status: str | None = Query(None),
    limit: int = Query(50, le=200),
    session: AsyncSession = Depends(get_session),
):
    """List pipeline runs with optional filters."""
    stmt = (
        select(PipelineRun)
        .options(selectinload(PipelineRun.node_runs))
        .order_by(PipelineRun.started_at.desc())
        .limit(limit)
    )
    if pipeline_id:
        stmt = stmt.where(PipelineRun.pipeline_id == pipeline_id)
    if status:
        stmt = stmt.where(PipelineRun.status == status)

    result = await session.execute(stmt)
    runs = result.scalars().all()
    return runs


@router.get("/{run_id}", response_model=PipelineRunResponse)
async def get_run(
    run_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Get a specific run with node-level details."""
    stmt = (
        select(PipelineRun)
        .options(selectinload(PipelineRun.node_runs))
        .where(PipelineRun.id == run_id)
    )
    result = await session.execute(stmt)
    run = result.scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.get("/{run_id}/events")
async def run_events(run_id: str):
    """SSE stream of execution events for a run."""

    async def event_generator():
        queue = get_event_queue(run_id)
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=60.0)
                yield {
                    "event": event.event,
                    "data": event.model_dump_json(),
                }
                if event.event == "stream_end":
                    break
            except asyncio.TimeoutError:
                yield {"event": "heartbeat", "data": "{}"}

    return EventSourceResponse(event_generator())


@router.post("/{run_id}/cancel")
async def cancel_run(
    run_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Cancel a running pipeline."""
    stmt = select(PipelineRun).where(PipelineRun.id == run_id)
    result = await session.execute(stmt)
    run = result.scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    if run.status != RunStatus.RUNNING.value:
        raise HTTPException(status_code=400, detail="Run is not in running state")

    run.status = RunStatus.CANCELLED.value
    return {"message": "Run cancelled"}

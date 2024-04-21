"""Pipeline CRUD endpoints."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dag import validate_dag
from app.core.scheduler import schedule_pipeline, unschedule_pipeline
from app.db import get_session
from app.models.pipeline import (
    Pipeline,
    PipelineCreate,
    PipelineResponse,
    PipelineUpdate,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/pipelines", tags=["pipelines"])


@router.get("", response_model=list[PipelineResponse])
async def list_pipelines(
    session: AsyncSession = Depends(get_session),
):
    """List all pipelines."""
    stmt = select(Pipeline).order_by(Pipeline.updated_at.desc())
    result = await session.execute(stmt)
    pipelines = result.scalars().all()
    return pipelines


@router.post("", response_model=PipelineResponse, status_code=201)
async def create_pipeline(
    body: PipelineCreate,
    session: AsyncSession = Depends(get_session),
):
    """Create a new pipeline."""
    nodes_raw = [n.model_dump() for n in body.nodes]
    edges_raw = [e.model_dump() for e in body.edges]

    if nodes_raw and edges_raw:
        try:
            validate_dag(nodes_raw, edges_raw)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    pipeline = Pipeline(
        name=body.name,
        description=body.description,
        nodes=nodes_raw,
        edges=edges_raw,
        schedule=body.schedule,
    )
    session.add(pipeline)
    await session.flush()

    if pipeline.schedule:
        schedule_pipeline(pipeline.id, pipeline.schedule)

    return pipeline


@router.get("/{pipeline_id}", response_model=PipelineResponse)
async def get_pipeline(
    pipeline_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Get a pipeline by ID."""
    stmt = select(Pipeline).where(Pipeline.id == pipeline_id)
    result = await session.execute(stmt)
    pipeline = result.scalar_one_or_none()
    if pipeline is None:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    return pipeline


@router.put("/{pipeline_id}", response_model=PipelineResponse)
async def update_pipeline(
    pipeline_id: str,
    body: PipelineUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Update an existing pipeline."""
    stmt = select(Pipeline).where(Pipeline.id == pipeline_id)
    result = await session.execute(stmt)
    pipeline = result.scalar_one_or_none()
    if pipeline is None:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    if body.name is not None:
        pipeline.name = body.name
    if body.description is not None:
        pipeline.description = body.description
    if body.nodes is not None:
        pipeline.nodes = [n.model_dump() for n in body.nodes]
    if body.edges is not None:
        pipeline.edges = [e.model_dump() for e in body.edges]

    if body.nodes is not None or body.edges is not None:
        try:
            validate_dag(pipeline.nodes or [], pipeline.edges or [])
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    if body.is_active is not None:
        pipeline.is_active = body.is_active

    old_schedule = pipeline.schedule
    if body.schedule is not None:
        pipeline.schedule = body.schedule

    pipeline.version += 1
    pipeline.updated_at = datetime.now(timezone.utc)
    await session.flush()

    # Update scheduler
    if pipeline.schedule and pipeline.schedule != old_schedule:
        schedule_pipeline(pipeline.id, pipeline.schedule)
    elif not pipeline.schedule and old_schedule:
        unschedule_pipeline(pipeline.id)

    return pipeline


@router.delete("/{pipeline_id}", status_code=204)
async def delete_pipeline(
    pipeline_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Delete a pipeline."""
    stmt = select(Pipeline).where(Pipeline.id == pipeline_id)
    result = await session.execute(stmt)
    pipeline = result.scalar_one_or_none()
    if pipeline is None:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    unschedule_pipeline(pipeline.id)
    await session.delete(pipeline)

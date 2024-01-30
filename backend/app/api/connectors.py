"""Connector CRUD endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models.connector import (
    ConnectorConfig,
    ConnectorCreate,
    ConnectorResponse,
    ConnectorUpdate,
)

router = APIRouter(prefix="/api/connectors", tags=["connectors"])


@router.get("", response_model=list[ConnectorResponse])
async def list_connectors(
    session: AsyncSession = Depends(get_session),
):
    """List all configured connectors."""
    stmt = select(ConnectorConfig).order_by(ConnectorConfig.created_at.desc())
    result = await session.execute(stmt)
    connectors = result.scalars().all()
    return connectors


@router.post("", response_model=ConnectorResponse, status_code=201)
async def create_connector(
    body: ConnectorCreate,
    session: AsyncSession = Depends(get_session),
):
    """Create a new connector configuration."""
    connector = ConnectorConfig(
        name=body.name,
        type=body.type.value,
        config=body.config,
    )
    session.add(connector)
    await session.flush()
    return connector


@router.get("/{connector_id}", response_model=ConnectorResponse)
async def get_connector(
    connector_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Get a connector by ID."""
    stmt = select(ConnectorConfig).where(ConnectorConfig.id == connector_id)
    result = await session.execute(stmt)
    connector = result.scalar_one_or_none()
    if connector is None:
        raise HTTPException(status_code=404, detail="Connector not found")
    return connector


@router.put("/{connector_id}", response_model=ConnectorResponse)
async def update_connector(
    connector_id: str,
    body: ConnectorUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Update a connector configuration."""
    stmt = select(ConnectorConfig).where(ConnectorConfig.id == connector_id)
    result = await session.execute(stmt)
    connector = result.scalar_one_or_none()
    if connector is None:
        raise HTTPException(status_code=404, detail="Connector not found")

    if body.name is not None:
        connector.name = body.name
    if body.config is not None:
        connector.config = body.config

    await session.flush()
    return connector


@router.delete("/{connector_id}", status_code=204)
async def delete_connector(
    connector_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Delete a connector configuration."""
    stmt = select(ConnectorConfig).where(ConnectorConfig.id == connector_id)
    result = await session.execute(stmt)
    connector = result.scalar_one_or_none()
    if connector is None:
        raise HTTPException(status_code=404, detail="Connector not found")

    await session.delete(connector)

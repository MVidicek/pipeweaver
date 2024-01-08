"""PipeWeaver FastAPI application."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import connectors, nodes, pipelines, runs
from app.config import settings
from app.core.scheduler import load_all_schedules, shutdown_scheduler, start_scheduler
from app.db import init_db

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown."""
    logger.info("Starting PipeWeaver v1.0.0")

    # Initialize database tables
    await init_db()

    # Start scheduler
    if settings.scheduler_enabled:
        start_scheduler()
        await load_all_schedules()
        logger.info("Scheduler initialized")

    yield

    # Shutdown
    if settings.scheduler_enabled:
        shutdown_scheduler()
    logger.info("PipeWeaver stopped")


app = FastAPI(
    title=settings.app_name,
    description="Build, run, and monitor data pipelines visually.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(pipelines.router)
app.include_router(runs.router)
app.include_router(connectors.router)
app.include_router(nodes.router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}

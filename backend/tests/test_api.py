"""Tests for API endpoints."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.db import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
async def setup_db():
    """Create tables before each test, drop after."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_health(client: AsyncClient):
    resp = await client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"


@pytest.mark.asyncio
async def test_pipeline_crud(client: AsyncClient):
    # Create
    resp = await client.post("/api/pipelines", json={
        "name": "Test Pipeline",
        "description": "A test",
        "nodes": [
            {"id": "n1", "type": "source", "subtype": "csv", "label": "CSV Source", "config": {"path": "in.csv"}},
            {"id": "n2", "type": "sink", "subtype": "csv", "label": "CSV Sink", "config": {"path": "out.csv"}},
        ],
        "edges": [{"id": "e1", "source": "n1", "target": "n2"}],
    })
    assert resp.status_code == 201
    pipeline = resp.json()
    pid = pipeline["id"]
    assert pipeline["name"] == "Test Pipeline"

    # List
    resp = await client.get("/api/pipelines")
    assert resp.status_code == 200
    assert len(resp.json()) == 1

    # Get
    resp = await client.get(f"/api/pipelines/{pid}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Test Pipeline"

    # Update
    resp = await client.put(f"/api/pipelines/{pid}", json={
        "name": "Updated Pipeline",
    })
    assert resp.status_code == 200
    assert resp.json()["name"] == "Updated Pipeline"
    assert resp.json()["version"] == 2

    # Delete
    resp = await client.delete(f"/api/pipelines/{pid}")
    assert resp.status_code == 204

    # Verify deleted
    resp = await client.get(f"/api/pipelines/{pid}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_pipeline_not_found(client: AsyncClient):
    resp = await client.get("/api/pipelines/nonexistent-id")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_connector_crud(client: AsyncClient):
    # Create
    resp = await client.post("/api/connectors", json={
        "name": "My Postgres",
        "type": "postgres",
        "config": {
            "host": "localhost",
            "port": 5432,
            "database": "testdb",
            "user": "admin",
        },
    })
    assert resp.status_code == 201
    connector = resp.json()
    cid = connector["id"]
    assert connector["name"] == "My Postgres"
    assert connector["type"] == "postgres"

    # List
    resp = await client.get("/api/connectors")
    assert resp.status_code == 200
    assert len(resp.json()) == 1

    # Update
    resp = await client.put(f"/api/connectors/{cid}", json={
        "name": "Production Postgres",
    })
    assert resp.status_code == 200
    assert resp.json()["name"] == "Production Postgres"

    # Delete
    resp = await client.delete(f"/api/connectors/{cid}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_node_types(client: AsyncClient):
    resp = await client.get("/api/nodes/types")
    assert resp.status_code == 200
    data = resp.json()
    assert "sources" in data
    assert "transforms" in data
    assert "sinks" in data
    source_subtypes = {s["subtype"] for s in data["sources"]}
    assert "postgres" in source_subtypes
    assert "csv" in source_subtypes
    transform_subtypes = {t["subtype"] for t in data["transforms"]}
    assert "filter" in transform_subtypes
    assert "map" in transform_subtypes


@pytest.mark.asyncio
async def test_runs_list_empty(client: AsyncClient):
    resp = await client.get("/api/runs")
    assert resp.status_code == 200
    assert resp.json() == []

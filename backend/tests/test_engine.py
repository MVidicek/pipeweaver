"""Tests for the pipeline execution engine using mock connectors."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, timezone

from app.core.engine import PipelineEngine
from app.models.run import RunStatus


class FakePipeline:
    """In-memory pipeline object for testing."""
    def __init__(self, pid, name, nodes, edges):
        self.id = pid
        self.name = name
        self.nodes = nodes
        self.edges = edges
        self.schedule = None
        self.is_active = True


class FakeSession:
    """Minimal async session mock that tracks added objects."""
    def __init__(self, pipeline):
        self._pipeline = pipeline
        self._objects: list = []

    async def execute(self, stmt):
        result = MagicMock()
        result.scalar_one_or_none.return_value = self._pipeline
        return result

    def add(self, obj):
        self._objects.append(obj)

    async def flush(self):
        pass

    async def commit(self):
        pass


@pytest.fixture
def mock_read():
    """Patch get_connector to return a mock that reads in-memory data."""
    data = [
        {"id": 1, "name": "Alice", "amount": 100},
        {"id": 2, "name": "Bob", "amount": 200},
        {"id": 3, "name": "Charlie", "amount": 50},
    ]
    connector = AsyncMock()
    connector.read = AsyncMock(return_value=data)
    connector.write = AsyncMock(return_value=len(data))
    return connector, data


@pytest.mark.asyncio
async def test_simple_pipeline_execution(mock_read):
    """Test a 3-node pipeline: source -> filter -> sink."""
    connector, source_data = mock_read

    nodes = [
        {"id": "src", "type": "source", "subtype": "csv", "config": {"path": "test.csv"}, "label": "CSV Source"},
        {"id": "flt", "type": "transform", "subtype": "filter", "config": {
            "conditions": [{"field": "amount", "operator": "gt", "value": 75}]
        }, "label": "Filter"},
        {"id": "snk", "type": "sink", "subtype": "csv", "config": {"path": "out.csv"}, "label": "CSV Sink"},
    ]
    edges = [
        {"source": "src", "target": "flt"},
        {"source": "flt", "target": "snk"},
    ]

    pipeline = FakePipeline("p1", "Test Pipeline", nodes, edges)
    session = FakeSession(pipeline)

    with patch("app.core.engine.get_connector", return_value=connector):
        engine = PipelineEngine(session)
        run = await engine.execute("p1")

    assert run.status == RunStatus.COMPLETED.value
    # Sink should have received filtered data (amount > 75 -> Alice, Bob)
    connector.write.assert_called_once()
    written_data = connector.write.call_args[0][0]
    assert len(written_data) == 2
    names = {r["name"] for r in written_data}
    assert names == {"Alice", "Bob"}


@pytest.mark.asyncio
async def test_pipeline_failure_marks_run_failed(mock_read):
    """Test that a node failure marks the run as failed."""
    connector, _ = mock_read
    connector.read = AsyncMock(side_effect=RuntimeError("Connection refused"))

    nodes = [
        {"id": "src", "type": "source", "subtype": "csv", "config": {"path": "x.csv"}, "label": "Source"},
        {"id": "snk", "type": "sink", "subtype": "csv", "config": {"path": "out.csv"}, "label": "Sink"},
    ]
    edges = [{"source": "src", "target": "snk"}]

    pipeline = FakePipeline("p2", "Failing Pipeline", nodes, edges)
    session = FakeSession(pipeline)

    with patch("app.core.engine.get_connector", return_value=connector):
        engine = PipelineEngine(session)
        run = await engine.execute("p2")

    assert run.status == RunStatus.FAILED.value
    assert "Connection refused" in run.error


@pytest.mark.asyncio
async def test_parallel_nodes_execute(mock_read):
    """Test that nodes in the same layer execute concurrently."""
    connector, source_data = mock_read

    nodes = [
        {"id": "src", "type": "source", "subtype": "csv", "config": {"path": "test.csv"}, "label": "Source"},
        {"id": "f1", "type": "transform", "subtype": "filter", "config": {
            "conditions": [{"field": "amount", "operator": "gt", "value": 75}]
        }, "label": "Filter 1"},
        {"id": "f2", "type": "transform", "subtype": "filter", "config": {
            "conditions": [{"field": "amount", "operator": "lt", "value": 150}]
        }, "label": "Filter 2"},
        {"id": "snk", "type": "sink", "subtype": "csv", "config": {"path": "out.csv"}, "label": "Sink"},
    ]
    edges = [
        {"source": "src", "target": "f1"},
        {"source": "src", "target": "f2"},
        {"source": "f1", "target": "snk"},
        {"source": "f2", "target": "snk"},
    ]

    pipeline = FakePipeline("p3", "Parallel Pipeline", nodes, edges)
    session = FakeSession(pipeline)

    with patch("app.core.engine.get_connector", return_value=connector):
        engine = PipelineEngine(session)
        run = await engine.execute("p3")

    assert run.status == RunStatus.COMPLETED.value

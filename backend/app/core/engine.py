"""Pipeline execution engine."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.connectors.base import get_connector
from app.core.dag import get_execution_layers, topological_sort, validate_dag
from app.models.pipeline import Pipeline, PipelineNode
from app.models.run import NodeRun, PipelineRun, RunEvent, RunStatus
from app.transforms import get_transform

logger = logging.getLogger(__name__)

# Global dict for active run event queues (run_id -> asyncio.Queue)
_run_events: dict[str, asyncio.Queue] = {}


def get_event_queue(run_id: str) -> asyncio.Queue:
    """Get or create an event queue for a run."""
    if run_id not in _run_events:
        _run_events[run_id] = asyncio.Queue()
    return _run_events[run_id]


def cleanup_event_queue(run_id: str) -> None:
    """Remove the event queue for a finished run."""
    _run_events.pop(run_id, None)


async def _emit(run_id: str, event: str, **kwargs: Any) -> None:
    """Push an event to the run's SSE queue."""
    queue = _run_events.get(run_id)
    if queue:
        await queue.put(
            RunEvent(
                event=event,
                timestamp=datetime.now(timezone.utc),
                **kwargs,
            )
        )


class PipelineEngine:
    """Executes a pipeline by walking the DAG in topological order."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def execute(self, pipeline_id: str) -> PipelineRun:
        """Load and execute a pipeline, returning the completed run record."""
        # Load pipeline
        stmt = select(Pipeline).where(Pipeline.id == pipeline_id)
        result = await self.session.execute(stmt)
        pipeline = result.scalar_one_or_none()
        if pipeline is None:
            raise ValueError(f"Pipeline {pipeline_id} not found")

        nodes = pipeline.nodes or []
        edges = pipeline.edges or []

        # Validate
        validate_dag(nodes, edges)

        # Create run record
        run = PipelineRun(
            pipeline_id=pipeline_id,
            status=RunStatus.RUNNING.value,
            started_at=datetime.now(timezone.utc),
        )
        self.session.add(run)
        await self.session.flush()

        # Create node run records
        node_runs: dict[str, NodeRun] = {}
        for node in nodes:
            nr = NodeRun(
                run_id=run.id,
                node_id=node["id"],
                status=RunStatus.PENDING.value,
            )
            self.session.add(nr)
            node_runs[node["id"]] = nr
        await self.session.flush()

        await _emit(run.id, "run_started", message=f"Pipeline {pipeline.name} started")

        # Build node lookup
        node_map: dict[str, dict] = {n["id"]: n for n in nodes}

        # Build reverse edge map: target -> list of source node IDs
        incoming: dict[str, list[str]] = {n["id"]: [] for n in nodes}
        for edge in edges:
            incoming[edge["target"]].append(edge["source"])

        # Data flowing between nodes: node_id -> output data
        node_outputs: dict[str, list[dict[str, Any]]] = {}

        try:
            layers = get_execution_layers(nodes, edges)
            for layer in layers:
                tasks = [
                    self._execute_node(
                        run.id,
                        node_map[nid],
                        node_runs[nid],
                        [node_outputs[src] for src in incoming[nid] if src in node_outputs],
                    )
                    for nid in layer
                ]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for nid, result_or_exc in zip(layer, results):
                    if isinstance(result_or_exc, Exception):
                        raise result_or_exc
                    node_outputs[nid] = result_or_exc

            run.status = RunStatus.COMPLETED.value
            run.completed_at = datetime.now(timezone.utc)
            await _emit(run.id, "run_completed", message="Pipeline completed")

        except Exception as e:
            logger.exception("Pipeline %s failed", pipeline_id)
            run.status = RunStatus.FAILED.value
            run.completed_at = datetime.now(timezone.utc)
            run.error = str(e)
            await _emit(
                run.id, "run_failed", message=f"Pipeline failed: {e}"
            )

        await self.session.commit()

        # Signal stream end
        await _emit(run.id, "stream_end", message="")
        cleanup_event_queue(run.id)

        return run

    async def _execute_node(
        self,
        run_id: str,
        node: dict[str, Any],
        node_run: NodeRun,
        input_data_sets: list[list[dict[str, Any]]],
    ) -> list[dict[str, Any]]:
        """Execute a single node and return its output data."""
        node_run.status = RunStatus.RUNNING.value
        node_run.started_at = datetime.now(timezone.utc)
        await _emit(
            run_id, "node_started", node_id=node["id"],
            status="running", message=f"Node {node.get('label', node['id'])} started",
        )

        try:
            node_type = node["type"]
            subtype = node["subtype"]
            config = node.get("config", {})

            if node_type == "source":
                connector = get_connector(subtype)
                output = await connector.read(config)

            elif node_type == "transform":
                # Merge all input data sets into one (unless it's a join)
                if subtype == "join":
                    transform = get_transform(subtype)
                    output = transform.execute(input_data_sets, config)
                else:
                    merged: list[dict[str, Any]] = []
                    for ds in input_data_sets:
                        merged.extend(ds)
                    transform = get_transform(subtype)
                    output = transform.execute(merged, config)

            elif node_type == "sink":
                merged = []
                for ds in input_data_sets:
                    merged.extend(ds)
                connector = get_connector(subtype)
                written = await connector.write(merged, config)
                node_run.records_processed = written
                output = merged

            else:
                raise ValueError(f"Unknown node type: {node_type}")

            node_run.records_processed = node_run.records_processed or len(output)
            node_run.status = RunStatus.COMPLETED.value
            node_run.completed_at = datetime.now(timezone.utc)
            await _emit(
                run_id, "node_completed", node_id=node["id"],
                status="completed", records_processed=len(output),
                message=f"Node completed: {len(output)} records",
            )
            return output

        except Exception as e:
            node_run.status = RunStatus.FAILED.value
            node_run.completed_at = datetime.now(timezone.utc)
            node_run.error = str(e)
            await _emit(
                run_id, "node_failed", node_id=node["id"],
                status="failed", message=f"Node failed: {e}",
            )
            raise

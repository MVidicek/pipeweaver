"""DAG validation, topological sorting, and execution layer extraction."""

from __future__ import annotations

from typing import Any


class DAGValidationError(Exception):
    """Raised when a pipeline graph is not a valid DAG."""


def _build_adjacency(
    nodes: list[dict[str, Any]], edges: list[dict[str, Any]]
) -> tuple[dict[str, list[str]], dict[str, list[str]], set[str]]:
    """Build adjacency lists (forward and reverse) and node id set."""
    node_ids = {n["id"] for n in nodes}
    forward: dict[str, list[str]] = {nid: [] for nid in node_ids}
    reverse: dict[str, list[str]] = {nid: [] for nid in node_ids}
    for edge in edges:
        src, tgt = edge["source"], edge["target"]
        if src not in node_ids:
            raise DAGValidationError(f"Edge references unknown source node: {src}")
        if tgt not in node_ids:
            raise DAGValidationError(f"Edge references unknown target node: {tgt}")
        forward[src].append(tgt)
        reverse[tgt].append(src)
    return forward, reverse, node_ids


def validate_dag(nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> bool:
    """Validate that nodes and edges form a valid DAG.

    Checks:
    - All edge endpoints reference existing nodes
    - No cycles exist (DFS-based detection)
    - No completely disconnected nodes (every node must have at least one edge,
      unless the pipeline has only one node)

    Returns True if valid, raises DAGValidationError otherwise.
    """
    if not nodes:
        raise DAGValidationError("Pipeline has no nodes")

    forward, reverse, node_ids = _build_adjacency(nodes, edges)

    # Check for disconnected nodes (only if >1 node)
    if len(node_ids) > 1:
        for nid in node_ids:
            if not forward[nid] and not reverse[nid]:
                raise DAGValidationError(f"Node {nid} is disconnected from the pipeline")

    # DFS cycle detection
    WHITE, GRAY, BLACK = 0, 1, 2
    color: dict[str, int] = {nid: WHITE for nid in node_ids}

    def dfs(node: str) -> None:
        color[node] = GRAY
        for neighbor in forward[node]:
            if color[neighbor] == GRAY:
                raise DAGValidationError(
                    f"Cycle detected involving node {neighbor}"
                )
            if color[neighbor] == WHITE:
                dfs(neighbor)
        color[node] = BLACK

    for nid in node_ids:
        if color[nid] == WHITE:
            dfs(nid)

    return True


def topological_sort(
    nodes: list[dict[str, Any]], edges: list[dict[str, Any]]
) -> list[str]:
    """Return node IDs in topological order (Kahn's algorithm).

    Raises DAGValidationError if the graph contains a cycle.
    """
    forward, reverse, node_ids = _build_adjacency(nodes, edges)
    in_degree: dict[str, int] = {nid: len(reverse[nid]) for nid in node_ids}

    queue: list[str] = sorted(
        [nid for nid, deg in in_degree.items() if deg == 0]
    )
    result: list[str] = []

    while queue:
        node = queue.pop(0)
        result.append(node)
        for neighbor in sorted(forward[node]):
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                queue.append(neighbor)

    if len(result) != len(node_ids):
        raise DAGValidationError("Cycle detected: not all nodes were processed")

    return result


def get_execution_layers(
    nodes: list[dict[str, Any]], edges: list[dict[str, Any]]
) -> list[list[str]]:
    """Group nodes into parallelizable layers.

    Nodes in the same layer have no dependencies on each other and can
    run concurrently.  Layer 0 contains source nodes (no incoming edges).
    """
    forward, reverse, node_ids = _build_adjacency(nodes, edges)
    in_degree: dict[str, int] = {nid: len(reverse[nid]) for nid in node_ids}

    current_layer = sorted([nid for nid, deg in in_degree.items() if deg == 0])
    layers: list[list[str]] = []

    while current_layer:
        layers.append(current_layer)
        next_layer: list[str] = []
        for node in current_layer:
            for neighbor in sorted(forward[node]):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    next_layer.append(neighbor)
        current_layer = sorted(next_layer)

    processed = sum(len(layer) for layer in layers)
    if processed != len(node_ids):
        raise DAGValidationError("Cycle detected: not all nodes were processed")

    return layers

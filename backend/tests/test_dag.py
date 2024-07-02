"""Tests for DAG validation, topological sort, and layer extraction."""

import pytest

from app.core.dag import (
    DAGValidationError,
    get_execution_layers,
    topological_sort,
    validate_dag,
)


def _node(nid: str) -> dict:
    return {"id": nid, "type": "transform", "subtype": "filter", "config": {}}


def _edge(src: str, tgt: str) -> dict:
    return {"source": src, "target": tgt}


# --- validate_dag ---


class TestValidateDAG:
    def test_valid_linear_dag(self):
        nodes = [_node("a"), _node("b"), _node("c")]
        edges = [_edge("a", "b"), _edge("b", "c")]
        assert validate_dag(nodes, edges) is True

    def test_valid_diamond_dag(self):
        nodes = [_node("a"), _node("b"), _node("c"), _node("d")]
        edges = [
            _edge("a", "b"),
            _edge("a", "c"),
            _edge("b", "d"),
            _edge("c", "d"),
        ]
        assert validate_dag(nodes, edges) is True

    def test_single_node_no_edges(self):
        nodes = [_node("a")]
        assert validate_dag(nodes, []) is True

    def test_empty_nodes_raises(self):
        with pytest.raises(DAGValidationError, match="no nodes"):
            validate_dag([], [])

    def test_cycle_raises(self):
        nodes = [_node("a"), _node("b"), _node("c")]
        edges = [_edge("a", "b"), _edge("b", "c"), _edge("c", "a")]
        with pytest.raises(DAGValidationError, match="[Cc]ycle"):
            validate_dag(nodes, edges)

    def test_self_loop_raises(self):
        nodes = [_node("a"), _node("b")]
        edges = [_edge("a", "b"), _edge("a", "a")]
        with pytest.raises(DAGValidationError, match="[Cc]ycle"):
            validate_dag(nodes, edges)

    def test_disconnected_node_raises(self):
        nodes = [_node("a"), _node("b"), _node("c")]
        edges = [_edge("a", "b")]
        with pytest.raises(DAGValidationError, match="disconnected"):
            validate_dag(nodes, edges)

    def test_invalid_edge_source(self):
        nodes = [_node("a"), _node("b")]
        edges = [_edge("x", "b")]
        with pytest.raises(DAGValidationError, match="unknown source"):
            validate_dag(nodes, edges)

    def test_invalid_edge_target(self):
        nodes = [_node("a"), _node("b")]
        edges = [_edge("a", "x")]
        with pytest.raises(DAGValidationError, match="unknown target"):
            validate_dag(nodes, edges)


# --- topological_sort ---


class TestTopologicalSort:
    def test_linear_order(self):
        nodes = [_node("a"), _node("b"), _node("c")]
        edges = [_edge("a", "b"), _edge("b", "c")]
        result = topological_sort(nodes, edges)
        assert result == ["a", "b", "c"]

    def test_diamond_order(self):
        nodes = [_node("a"), _node("b"), _node("c"), _node("d")]
        edges = [
            _edge("a", "b"),
            _edge("a", "c"),
            _edge("b", "d"),
            _edge("c", "d"),
        ]
        result = topological_sort(nodes, edges)
        assert result.index("a") < result.index("b")
        assert result.index("a") < result.index("c")
        assert result.index("b") < result.index("d")
        assert result.index("c") < result.index("d")

    def test_cycle_raises(self):
        nodes = [_node("a"), _node("b")]
        edges = [_edge("a", "b"), _edge("b", "a")]
        with pytest.raises(DAGValidationError, match="[Cc]ycle"):
            topological_sort(nodes, edges)

    def test_single_node(self):
        nodes = [_node("a")]
        result = topological_sort(nodes, [])
        assert result == ["a"]


# --- get_execution_layers ---


class TestExecutionLayers:
    def test_linear_layers(self):
        nodes = [_node("a"), _node("b"), _node("c")]
        edges = [_edge("a", "b"), _edge("b", "c")]
        layers = get_execution_layers(nodes, edges)
        assert layers == [["a"], ["b"], ["c"]]

    def test_parallel_layer(self):
        nodes = [_node("a"), _node("b"), _node("c"), _node("d")]
        edges = [_edge("a", "b"), _edge("a", "c"), _edge("b", "d"), _edge("c", "d")]
        layers = get_execution_layers(nodes, edges)
        assert layers[0] == ["a"]
        assert sorted(layers[1]) == ["b", "c"]
        assert layers[2] == ["d"]

    def test_multiple_sources(self):
        nodes = [_node("s1"), _node("s2"), _node("t")]
        edges = [_edge("s1", "t"), _edge("s2", "t")]
        layers = get_execution_layers(nodes, edges)
        assert sorted(layers[0]) == ["s1", "s2"]
        assert layers[1] == ["t"]

    def test_cycle_raises(self):
        nodes = [_node("a"), _node("b")]
        edges = [_edge("a", "b"), _edge("b", "a")]
        with pytest.raises(DAGValidationError):
            get_execution_layers(nodes, edges)

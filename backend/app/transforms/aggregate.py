"""Group-by aggregation transform."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from app.transforms import BaseTransform, register_transform


def _aggregate_values(values: list[Any], func: str) -> Any:
    """Apply an aggregation function to a list of values."""
    # Filter out None values for numeric operations
    numeric = [v for v in values if v is not None]

    if func == "count":
        return len(values)
    if func == "sum":
        return sum(float(v) for v in numeric) if numeric else 0
    if func == "avg":
        if not numeric:
            return None
        total = sum(float(v) for v in numeric)
        return total / len(numeric)
    if func == "min":
        if not numeric:
            return None
        return min(numeric)
    if func == "max":
        if not numeric:
            return None
        return max(numeric)

    raise ValueError(f"Unknown aggregation function: {func}")


@register_transform("aggregate")
class AggregateTransform(BaseTransform):
    """Group by fields and apply aggregation functions.

    Config:
        group_by: list of column names to group by
        aggregations: list of {field, function, alias}
            function: sum, avg, min, max, count
            alias: output column name (default: field_function)
    """

    def execute(
        self, data: list[dict[str, Any]], config: dict[str, Any]
    ) -> list[dict[str, Any]]:
        group_by = config.get("group_by", [])
        aggregations = config.get("aggregations", [])

        if not aggregations:
            return data

        # Group records
        groups: dict[tuple, list[dict[str, Any]]] = defaultdict(list)
        for record in data:
            key = tuple(record.get(col) for col in group_by)
            groups[key].append(record)

        # Apply aggregations to each group
        result: list[dict[str, Any]] = []
        for key, records in groups.items():
            row: dict[str, Any] = {}

            # Include group-by columns
            for col, val in zip(group_by, key):
                row[col] = val

            # Apply each aggregation
            for agg in aggregations:
                field = agg["field"]
                func = agg["function"]
                alias = agg.get("alias", f"{field}_{func}")
                values = [r.get(field) for r in records]
                row[alias] = _aggregate_values(values, func)

            result.append(row)

        return result

    @classmethod
    def config_schema(cls) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "group_by": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "aggregations": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "field": {"type": "string"},
                            "function": {
                                "type": "string",
                                "enum": ["sum", "avg", "min", "max", "count"],
                            },
                            "alias": {"type": "string"},
                        },
                        "required": ["field", "function"],
                    },
                },
            },
        }

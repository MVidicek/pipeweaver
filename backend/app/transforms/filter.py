"""Row filtering transform."""

from __future__ import annotations

import operator
from typing import Any

from app.transforms import BaseTransform, register_transform

OPERATORS = {
    "eq": operator.eq,
    "neq": operator.ne,
    "gt": operator.gt,
    "gte": operator.ge,
    "lt": operator.lt,
    "lte": operator.le,
}


def _coerce(value: Any, target: Any) -> Any:
    """Try to coerce value to the same type as target for comparison."""
    if target is None:
        return value
    if isinstance(target, (int, float)):
        try:
            return type(target)(value)
        except (ValueError, TypeError):
            return value
    return value


def _check_condition(record: dict[str, Any], condition: dict[str, Any]) -> bool:
    """Evaluate a single filter condition against a record."""
    field = condition["field"]
    op = condition["operator"]
    value = condition.get("value")
    record_value = record.get(field)

    if op == "is_null":
        return record_value is None
    if op == "is_not_null":
        return record_value is not None
    if op == "contains":
        return value is not None and str(value) in str(record_value or "")
    if op == "not_contains":
        return value is not None and str(value) not in str(record_value or "")

    if op in OPERATORS:
        if record_value is None:
            return False
        coerced = _coerce(value, record_value)
        return OPERATORS[op](record_value, coerced)

    raise ValueError(f"Unknown operator: {op}")


@register_transform("filter")
class FilterTransform(BaseTransform):
    """Filter rows based on conditions.

    Config:
        conditions: list of {field, operator, value}
        logic: 'and' (default) or 'or'
    """

    def execute(
        self, data: list[dict[str, Any]], config: dict[str, Any]
    ) -> list[dict[str, Any]]:
        conditions = config.get("conditions", [])
        if not conditions:
            return data

        logic = config.get("logic", "and")

        result: list[dict[str, Any]] = []
        for record in data:
            checks = [_check_condition(record, c) for c in conditions]
            if logic == "or":
                if any(checks):
                    result.append(record)
            else:
                if all(checks):
                    result.append(record)

        return result

    @classmethod
    def config_schema(cls) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "conditions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "field": {"type": "string"},
                            "operator": {
                                "type": "string",
                                "enum": [
                                    "eq", "neq", "gt", "gte", "lt", "lte",
                                    "contains", "not_contains",
                                    "is_null", "is_not_null",
                                ],
                            },
                            "value": {},
                        },
                        "required": ["field", "operator"],
                    },
                },
                "logic": {"type": "string", "enum": ["and", "or"], "default": "and"},
            },
        }

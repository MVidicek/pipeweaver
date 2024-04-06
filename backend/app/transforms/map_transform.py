"""Column mapping and transformation."""

from __future__ import annotations

import logging
from typing import Any

from app.transforms import BaseTransform, register_transform

logger = logging.getLogger(__name__)


@register_transform("map")
class MapTransform(BaseTransform):
    """Rename columns, add computed columns, drop columns.

    Config:
        rename: dict mapping old_name -> new_name
        computed: list of {name, expression} — Python expression evaluated per row
        drop: list of column names to remove
    """

    def execute(
        self, data: list[dict[str, Any]], config: dict[str, Any]
    ) -> list[dict[str, Any]]:
        rename_map = config.get("rename", {})
        computed = config.get("computed", [])
        drop_cols = set(config.get("drop", []))

        result: list[dict[str, Any]] = []

        for record in data:
            row = dict(record)

            # Rename columns
            for old_name, new_name in rename_map.items():
                if old_name in row:
                    row[new_name] = row.pop(old_name)

            # Add computed columns (evaluated as Python expressions)
            for comp in computed:
                col_name = comp["name"]
                expression = comp["expression"]
                try:
                    # Provide row values as local variables for the expression
                    row[col_name] = eval(expression, {"__builtins__": {}}, row)  # noqa: S307
                except Exception as exc:
                    logger.warning(
                        "Computed column %r failed for expression %r: %s",
                        col_name, expression, exc,
                    )
                    row[col_name] = None

            # Drop columns
            for col in drop_cols:
                row.pop(col, None)

            result.append(row)

        return result

    @classmethod
    def config_schema(cls) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "rename": {
                    "type": "object",
                    "description": "Mapping of old_name -> new_name",
                },
                "computed": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "expression": {"type": "string"},
                        },
                        "required": ["name", "expression"],
                    },
                },
                "drop": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
        }

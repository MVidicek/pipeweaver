"""Join two data streams on key fields."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from app.transforms import BaseTransform, register_transform


@register_transform("join")
class JoinTransform(BaseTransform):
    """Merge two data streams on shared key fields.

    This transform expects TWO input data sets (passed as a list of lists).

    Config:
        left_key: column name to join on from left dataset
        right_key: column name to join on from right dataset
        join_type: 'inner', 'left', 'right', or 'outer' (default: 'inner')
        right_prefix: prefix for right-side columns on name collision (default: 'right_')
    """

    def execute(
        self,
        data: list[list[dict[str, Any]]],
        config: dict[str, Any],
    ) -> list[dict[str, Any]]:
        if not isinstance(data, list) or len(data) < 2:
            raise ValueError(
                "Join transform requires exactly 2 input data sets"
            )

        left_data = data[0]
        right_data = data[1]
        left_key = config["left_key"]
        right_key = config["right_key"]
        join_type = config.get("join_type", "inner")
        right_prefix = config.get("right_prefix", "right_")

        # Index right side by key
        right_index: dict[Any, list[dict[str, Any]]] = defaultdict(list)
        for record in right_data:
            right_index[record.get(right_key)].append(record)

        def _merge(left: dict, right: dict) -> dict:
            merged = dict(left)
            for k, v in right.items():
                if k in merged and k != left_key:
                    merged[f"{right_prefix}{k}"] = v
                elif k not in merged:
                    merged[k] = v
            return merged

        result: list[dict[str, Any]] = []
        matched_right_keys: set = set()

        for left_record in left_data:
            lk = left_record.get(left_key)
            right_matches = right_index.get(lk, [])

            if right_matches:
                matched_right_keys.add(lk)
                for right_record in right_matches:
                    result.append(_merge(left_record, right_record))
            elif join_type in ("left", "outer"):
                result.append(dict(left_record))

        if join_type in ("right", "outer"):
            for right_record in right_data:
                rk = right_record.get(right_key)
                if rk not in matched_right_keys:
                    result.append(dict(right_record))

        return result

    @classmethod
    def config_schema(cls) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "left_key": {"type": "string"},
                "right_key": {"type": "string"},
                "join_type": {
                    "type": "string",
                    "enum": ["inner", "left", "right", "outer"],
                    "default": "inner",
                },
                "right_prefix": {"type": "string", "default": "right_"},
            },
            "required": ["left_key", "right_key"],
        }

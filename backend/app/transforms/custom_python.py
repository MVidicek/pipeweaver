"""Custom Python code transform with sandboxed execution."""

from __future__ import annotations

from typing import Any

from app.core.sandbox import execute_sandboxed
from app.transforms import BaseTransform, register_transform


@register_transform("custom_python")
class CustomPythonTransform(BaseTransform):
    """Execute user-provided Python code to transform data.

    The code receives a `data` variable (list of dicts) and must assign
    the transformed output to a variable called `result`.

    Example code:
        result = [row for row in data if row['amount'] > 100]

    Config:
        code: Python code string
    """

    def execute(
        self, data: list[dict[str, Any]], config: dict[str, Any]
    ) -> list[dict[str, Any]]:
        code = config.get("code", "")
        if not code.strip():
            return data

        return execute_sandboxed(code, data)

    @classmethod
    def config_schema(cls) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": (
                        "Python code that transforms `data` (list of dicts) "
                        "and assigns the result to `result`."
                    ),
                },
            },
            "required": ["code"],
        }

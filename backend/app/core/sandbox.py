"""Sandboxed execution of user-provided Python code."""

from __future__ import annotations

import ast
from typing import Any

ALLOWED_BUILTINS = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "enumerate": enumerate,
    "filter": filter,
    "float": float,
    "frozenset": frozenset,
    "int": int,
    "isinstance": isinstance,
    "len": len,
    "list": list,
    "map": map,
    "max": max,
    "min": min,
    "print": print,
    "range": range,
    "round": round,
    "set": set,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "type": type,
    "zip": zip,
}

FORBIDDEN_NAMES = {
    "__import__",
    "eval",
    "exec",
    "compile",
    "open",
    "getattr",
    "setattr",
    "delattr",
    "globals",
    "locals",
    "vars",
    "__builtins__",
    "breakpoint",
    "exit",
    "quit",
}


class SandboxError(Exception):
    """Raised when sandboxed code does something disallowed."""


def _validate_ast(code: str) -> None:
    """Walk the AST and reject dangerous constructs."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        raise SandboxError(f"Syntax error in user code: {e}") from e

    for node in ast.walk(tree):
        if isinstance(node, ast.Import | ast.ImportFrom):
            raise SandboxError("Import statements are not allowed in sandboxed code")
        if isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            raise SandboxError(f"Use of '{node.id}' is not allowed in sandboxed code")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise SandboxError(
                f"Access to dunder attribute '{node.attr}' is not allowed"
            )


def execute_sandboxed(
    code: str,
    data: list[dict[str, Any]],
    timeout_seconds: int = 10,
) -> list[dict[str, Any]]:
    """Execute user-provided Python code in a restricted environment.

    The code receives `data` (a list of dicts) and must assign the result
    to a variable called `result`.

    Returns the value of `result` after execution.
    """
    _validate_ast(code)

    sandbox_globals: dict[str, Any] = {"__builtins__": ALLOWED_BUILTINS}
    sandbox_locals: dict[str, Any] = {"data": data}

    try:
        exec(code, sandbox_globals, sandbox_locals)  # noqa: S102
    except Exception as e:
        raise SandboxError(f"Error executing user code: {type(e).__name__}: {e}") from e

    if "result" not in sandbox_locals:
        raise SandboxError(
            "User code must assign output to a variable called 'result'"
        )

    result = sandbox_locals["result"]
    if not isinstance(result, list):
        raise SandboxError(
            f"'result' must be a list of dicts, got {type(result).__name__}"
        )

    return result

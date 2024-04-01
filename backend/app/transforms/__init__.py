"""Transform registry and base interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseTransform(ABC):
    """Base class for all data transforms."""

    @abstractmethod
    def execute(
        self, data: list[dict[str, Any]] | list[list[dict[str, Any]]], config: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """Transform data according to config. Returns transformed records."""

    @classmethod
    def config_schema(cls) -> dict[str, Any]:
        """Return JSON Schema for this transform's config."""
        return {}


_TRANSFORM_REGISTRY: dict[str, type[BaseTransform]] = {}


def register_transform(name: str):
    """Decorator to register a transform class."""
    def decorator(cls: type[BaseTransform]):
        _TRANSFORM_REGISTRY[name] = cls
        return cls
    return decorator


def get_transform(name: str) -> BaseTransform:
    """Instantiate a transform by name."""
    import app.transforms.aggregate  # noqa: F401
    import app.transforms.custom_python  # noqa: F401
    import app.transforms.filter  # noqa: F401
    import app.transforms.join  # noqa: F401
    import app.transforms.map_transform  # noqa: F401

    cls = _TRANSFORM_REGISTRY.get(name)
    if cls is None:
        raise ValueError(f"Unknown transform type: {name}")
    return cls()


def list_transform_types() -> list[dict[str, Any]]:
    """Return metadata for all registered transforms."""
    import app.transforms.aggregate  # noqa: F401
    import app.transforms.custom_python  # noqa: F401
    import app.transforms.filter  # noqa: F401
    import app.transforms.join  # noqa: F401
    import app.transforms.map_transform  # noqa: F401

    return [
        {"name": name, "config_schema": cls.config_schema()}
        for name, cls in sorted(_TRANSFORM_REGISTRY.items())
    ]

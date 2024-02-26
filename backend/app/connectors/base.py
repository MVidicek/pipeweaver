"""Base connector interface and connector registry."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseConnector(ABC):
    """Abstract base for all data connectors (sources and sinks)."""

    @abstractmethod
    async def read(self, config: dict[str, Any]) -> list[dict[str, Any]]:
        """Read data from source. Returns a list of records (dicts)."""

    @abstractmethod
    async def write(self, data: list[dict[str, Any]], config: dict[str, Any]) -> int:
        """Write data to sink. Returns the number of records written."""

    @classmethod
    def config_schema(cls) -> dict[str, Any]:
        """Return a JSON Schema describing this connector's config fields."""
        return {}


_REGISTRY: dict[str, type[BaseConnector]] = {}


def register_connector(name: str):
    """Decorator to register a connector class."""
    def decorator(cls: type[BaseConnector]):
        _REGISTRY[name] = cls
        return cls
    return decorator


def get_connector(name: str) -> BaseConnector:
    """Instantiate a connector by name."""
    # Lazy-import all connectors to populate registry
    import app.connectors.csv_file  # noqa: F401
    import app.connectors.mysql  # noqa: F401
    import app.connectors.postgres  # noqa: F401
    import app.connectors.rest_api  # noqa: F401
    import app.connectors.s3  # noqa: F401

    cls = _REGISTRY.get(name)
    if cls is None:
        raise ValueError(f"Unknown connector type: {name}")
    return cls()


def list_connector_types() -> list[dict[str, Any]]:
    """Return metadata for all registered connectors."""
    # Trigger registration
    import app.connectors.csv_file  # noqa: F401
    import app.connectors.mysql  # noqa: F401
    import app.connectors.postgres  # noqa: F401
    import app.connectors.rest_api  # noqa: F401
    import app.connectors.s3  # noqa: F401

    return [
        {"name": name, "config_schema": cls.config_schema()}
        for name, cls in sorted(_REGISTRY.items())
    ]

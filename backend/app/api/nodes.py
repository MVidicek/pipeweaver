"""Available node types endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from app.connectors.base import list_connector_types
from app.transforms import list_transform_types

router = APIRouter(prefix="/api/nodes", tags=["nodes"])


@router.get("/types")
async def get_node_types():
    """Return all available node types with their config schemas.

    Groups nodes into sources, transforms, and sinks.
    """
    connectors = list_connector_types()
    transforms = list_transform_types()

    return {
        "sources": [
            {
                "type": "source",
                "subtype": c["name"],
                "label": c["name"].replace("_", " ").title(),
                "config_schema": c["config_schema"],
            }
            for c in connectors
        ],
        "transforms": [
            {
                "type": "transform",
                "subtype": t["name"],
                "label": t["name"].replace("_", " ").title(),
                "config_schema": t["config_schema"],
            }
            for t in transforms
        ],
        "sinks": [
            {
                "type": "sink",
                "subtype": c["name"],
                "label": c["name"].replace("_", " ").title(),
                "config_schema": c["config_schema"],
            }
            for c in connectors
        ],
    }

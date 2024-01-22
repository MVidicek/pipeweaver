import uuid
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class ConnectorType(str, Enum):
    POSTGRES = "postgres"
    MYSQL = "mysql"
    REST_API = "rest_api"
    S3 = "s3"
    CSV = "csv"


class ConnectorConfig(Base):
    __tablename__ = "connector_configs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    config: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )


# --- Pydantic schemas ---


class ConnectorCreate(BaseModel):
    name: str
    type: ConnectorType
    config: dict[str, Any] = Field(default_factory=dict)


class ConnectorUpdate(BaseModel):
    name: str | None = None
    config: dict[str, Any] | None = None


class ConnectorResponse(BaseModel):
    id: str
    name: str
    type: str
    config: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}

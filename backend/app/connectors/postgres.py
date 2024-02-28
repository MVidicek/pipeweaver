"""PostgreSQL source/sink connector."""

from __future__ import annotations

import re
from typing import Any

from app.connectors.base import BaseConnector, register_connector

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _quote_ident(name: str) -> str:
    """Quote a SQL identifier to prevent injection."""
    if not _IDENTIFIER_RE.match(name):
        raise ValueError(f"Invalid SQL identifier: {name!r}")
    return f'"{name}"'


@register_connector("postgres")
class PostgresConnector(BaseConnector):
    """Read from and write to PostgreSQL databases using asyncpg."""

    async def read(self, config: dict[str, Any]) -> list[dict[str, Any]]:
        """Execute a SELECT query and return rows as dicts.

        Config:
            host, port, database, user, password: connection params
            query: SQL SELECT statement to execute
        """
        import asyncpg

        conn = await asyncpg.connect(
            host=config.get("host", "localhost"),
            port=config.get("port", 5432),
            database=config["database"],
            user=config["user"],
            password=config.get("password", ""),
        )
        try:
            rows = await conn.fetch(config["query"])
            return [dict(row) for row in rows]
        finally:
            await conn.close()

    async def write(self, data: list[dict[str, Any]], config: dict[str, Any]) -> int:
        """Insert records into a PostgreSQL table.

        Config:
            host, port, database, user, password: connection params
            table: target table name
            mode: 'insert' (default), 'upsert', or 'replace'
            conflict_column: column for ON CONFLICT (upsert mode)
        """
        if not data:
            return 0

        import asyncpg

        conn = await asyncpg.connect(
            host=config.get("host", "localhost"),
            port=config.get("port", 5432),
            database=config["database"],
            user=config["user"],
            password=config.get("password", ""),
        )
        try:
            table = _quote_ident(config["table"])
            columns = list(data[0].keys())
            col_list = ", ".join(_quote_ident(c) for c in columns)
            placeholders = ", ".join(f"${i+1}" for i in range(len(columns)))

            mode = config.get("mode", "insert")
            if mode == "replace":
                await conn.execute(f"TRUNCATE TABLE {table}")

            sql = f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})"

            if mode == "upsert" and "conflict_column" in config:
                conflict_col = _quote_ident(config["conflict_column"])
                update_cols = [c for c in columns if c != config["conflict_column"]]
                update_clause = ", ".join(
                    f"{_quote_ident(c)} = EXCLUDED.{_quote_ident(c)}"
                    for c in update_cols
                )
                sql += f" ON CONFLICT ({conflict_col}) DO UPDATE SET {update_clause}"

            for row in data:
                values = [row.get(c) for c in columns]
                await conn.execute(sql, *values)

            return len(data)
        finally:
            await conn.close()

    @classmethod
    def config_schema(cls) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "host": {"type": "string", "default": "localhost"},
                "port": {"type": "integer", "default": 5432},
                "database": {"type": "string"},
                "user": {"type": "string"},
                "password": {"type": "string"},
                "query": {"type": "string", "description": "SELECT query (source mode)"},
                "table": {"type": "string", "description": "Target table (sink mode)"},
                "mode": {
                    "type": "string",
                    "enum": ["insert", "upsert", "replace"],
                    "default": "insert",
                },
                "conflict_column": {"type": "string"},
            },
            "required": ["database", "user"],
        }

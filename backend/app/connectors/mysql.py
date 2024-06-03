"""MySQL source/sink connector."""

from __future__ import annotations

import re
from typing import Any

from app.connectors.base import BaseConnector, register_connector

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _quote_ident(name: str) -> str:
    """Quote a MySQL identifier with backticks to prevent injection."""
    if not _IDENTIFIER_RE.match(name):
        raise ValueError(f"Invalid SQL identifier: {name!r}")
    return f"`{name}`"


@register_connector("mysql")
class MySQLConnector(BaseConnector):
    """Read from and write to MySQL databases using aiomysql."""

    async def read(self, config: dict[str, Any]) -> list[dict[str, Any]]:
        """Execute a SELECT query and return rows as dicts.

        Config:
            host, port, database (or db), user, password: connection params
            query: SQL SELECT statement
        """
        import aiomysql

        conn = await aiomysql.connect(
            host=config.get("host", "localhost"),
            port=config.get("port", 3306),
            db=config.get("database", config.get("db", "")),
            user=config["user"],
            password=config.get("password", ""),
        )
        try:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(config["query"])
                rows = await cur.fetchall()
                return [dict(row) for row in rows]
        finally:
            conn.close()

    async def write(self, data: list[dict[str, Any]], config: dict[str, Any]) -> int:
        """Insert records into a MySQL table.

        Config:
            host, port, database (or db), user, password: connection params
            table: target table name
            mode: 'insert' (default), 'upsert', or 'replace'
        """
        if not data:
            return 0

        import aiomysql

        conn = await aiomysql.connect(
            host=config.get("host", "localhost"),
            port=config.get("port", 3306),
            db=config.get("database", config.get("db", "")),
            user=config["user"],
            password=config.get("password", ""),
        )
        try:
            table = _quote_ident(config["table"])
            columns = list(data[0].keys())
            col_list = ", ".join(_quote_ident(c) for c in columns)
            placeholders = ", ".join(["%s"] * len(columns))

            mode = config.get("mode", "insert")

            async with conn.cursor() as cur:
                if mode == "replace":
                    await cur.execute(f"TRUNCATE TABLE {table}")

                if mode == "upsert":
                    update_clause = ", ".join(
                        f"{_quote_ident(c)} = VALUES({_quote_ident(c)})"
                        for c in columns
                    )
                    sql = (
                        f"INSERT INTO {table} ({col_list}) VALUES ({placeholders}) "
                        f"ON DUPLICATE KEY UPDATE {update_clause}"
                    )
                else:
                    sql = f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})"

                for row in data:
                    values = tuple(row.get(c) for c in columns)
                    await cur.execute(sql, values)

                await conn.commit()
            return len(data)
        finally:
            conn.close()

    @classmethod
    def config_schema(cls) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "host": {"type": "string", "default": "localhost"},
                "port": {"type": "integer", "default": 3306},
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
            },
            "required": ["database", "user"],
        }

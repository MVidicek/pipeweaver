"""CSV/Parquet local file source/sink connector."""

from __future__ import annotations

import csv
import io
from typing import Any

from app.connectors.base import BaseConnector, register_connector


@register_connector("csv")
class CSVFileConnector(BaseConnector):
    """Read from and write to local CSV files."""

    async def read(self, config: dict[str, Any]) -> list[dict[str, Any]]:
        """Read records from a local CSV file.

        Config:
            path: file path to read
            delimiter: CSV delimiter (default: ',')
            encoding: file encoding (default: 'utf-8')
            has_header: whether the first row is a header (default: True)
        """
        import aiofiles

        path = config["path"]
        delimiter = config.get("delimiter", ",")
        encoding = config.get("encoding", "utf-8")
        has_header = config.get("has_header", True)

        # Check for Parquet files
        if path.lower().endswith(".parquet"):
            return await self._read_parquet(path)

        async with aiofiles.open(path, mode="r", encoding=encoding) as f:
            content = await f.read()

        reader = csv.DictReader(
            io.StringIO(content),
            delimiter=delimiter,
        )

        if not has_header:
            # Reset and use numeric column names
            lines = content.strip().split("\n")
            if lines:
                num_cols = len(lines[0].split(delimiter))
                fieldnames = [f"col_{i}" for i in range(num_cols)]
                reader = csv.DictReader(
                    io.StringIO(content),
                    fieldnames=fieldnames,
                    delimiter=delimiter,
                )

        return [dict(row) for row in reader]

    async def _read_parquet(self, path: str) -> list[dict[str, Any]]:
        """Read a Parquet file using polars if available, otherwise pyarrow."""
        import asyncio

        def _read():
            try:
                import polars as pl
                df = pl.read_parquet(path)
                return df.to_dicts()
            except ImportError:
                pass

            try:
                import pyarrow.parquet as pq
                table = pq.read_table(path)
                return table.to_pylist()
            except ImportError:
                raise RuntimeError(
                    "Reading Parquet files requires either 'polars' or 'pyarrow' to be installed"
                )

        return await asyncio.get_event_loop().run_in_executor(None, _read)

    async def write(self, data: list[dict[str, Any]], config: dict[str, Any]) -> int:
        """Write records to a local CSV file.

        Config:
            path: output file path
            delimiter: CSV delimiter (default: ',')
            encoding: file encoding (default: 'utf-8')
            mode: 'overwrite' (default) or 'append'
        """
        if not data:
            return 0

        import aiofiles

        path = config["path"]

        # Parquet output
        if path.lower().endswith(".parquet"):
            return await self._write_parquet(data, path)

        delimiter = config.get("delimiter", ",")
        encoding = config.get("encoding", "utf-8")
        write_mode = config.get("mode", "overwrite")
        file_mode = "a" if write_mode == "append" else "w"

        columns = list(data[0].keys())

        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=columns, delimiter=delimiter)

        if file_mode == "w" or write_mode != "append":
            writer.writeheader()
        writer.writerows(data)

        async with aiofiles.open(path, mode=file_mode, encoding=encoding) as f:
            await f.write(output.getvalue())

        return len(data)

    async def _write_parquet(self, data: list[dict[str, Any]], path: str) -> int:
        """Write to Parquet using polars if available."""
        import asyncio

        def _write():
            try:
                import polars as pl
                df = pl.DataFrame(data)
                df.write_parquet(path)
                return len(data)
            except ImportError:
                pass

            try:
                import pyarrow as pa
                import pyarrow.parquet as pq
                table = pa.Table.from_pylist(data)
                pq.write_table(table, path)
                return len(data)
            except ImportError:
                raise RuntimeError(
                    "Writing Parquet files requires 'polars' or 'pyarrow'"
                )

        return await asyncio.get_event_loop().run_in_executor(None, _write)

    @classmethod
    def config_schema(cls) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path"},
                "delimiter": {"type": "string", "default": ","},
                "encoding": {"type": "string", "default": "utf-8"},
                "has_header": {"type": "boolean", "default": True},
                "mode": {
                    "type": "string",
                    "enum": ["overwrite", "append"],
                    "default": "overwrite",
                },
            },
            "required": ["path"],
        }

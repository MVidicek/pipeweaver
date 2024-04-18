"""S3 source/sink connector."""

from __future__ import annotations

import csv
import io
import json
from typing import Any

from app.connectors.base import BaseConnector, register_connector


@register_connector("s3")
class S3Connector(BaseConnector):
    """Read from and write to AWS S3 buckets (CSV and JSON formats)."""

    def _get_client(self, config: dict[str, Any]):
        import boto3

        kwargs: dict[str, Any] = {}
        if config.get("aws_access_key_id"):
            kwargs["aws_access_key_id"] = config["aws_access_key_id"]
            kwargs["aws_secret_access_key"] = config.get("aws_secret_access_key", "")
        if config.get("region"):
            kwargs["region_name"] = config["region"]
        if config.get("endpoint_url"):
            kwargs["endpoint_url"] = config["endpoint_url"]

        return boto3.client("s3", **kwargs)

    async def read(self, config: dict[str, Any]) -> list[dict[str, Any]]:
        """Read a file from S3 and return records.

        Config:
            bucket: S3 bucket name
            key: Object key (file path in bucket)
            format: 'csv' or 'json' (default: inferred from key extension)
            aws_access_key_id, aws_secret_access_key, region: AWS credentials
            endpoint_url: custom S3 endpoint (for MinIO, etc.)
            csv_delimiter: delimiter for CSV files (default: ',')
        """
        import asyncio

        def _read():
            client = self._get_client(config)
            obj = client.get_object(Bucket=config["bucket"], Key=config["key"])
            body = obj["Body"].read().decode("utf-8")

            fmt = config.get("format")
            if fmt is None:
                key = config["key"].lower()
                fmt = "json" if key.endswith(".json") else "csv"

            if fmt == "json":
                parsed = json.loads(body)
                if isinstance(parsed, list):
                    return parsed
                return [parsed]
            else:
                delimiter = config.get("csv_delimiter", ",")
                reader = csv.DictReader(io.StringIO(body), delimiter=delimiter)
                return [dict(row) for row in reader]

        return await asyncio.get_event_loop().run_in_executor(None, _read)

    async def write(self, data: list[dict[str, Any]], config: dict[str, Any]) -> int:
        """Write records to an S3 object.

        Config:
            bucket: S3 bucket name
            key: Object key (file path in bucket)
            format: 'csv' or 'json' (default: inferred from key extension)
            aws_access_key_id, aws_secret_access_key, region: AWS credentials
        """
        if not data:
            return 0

        import asyncio

        def _write():
            client = self._get_client(config)

            fmt = config.get("format")
            if fmt is None:
                key = config["key"].lower()
                fmt = "json" if key.endswith(".json") else "csv"

            if fmt == "json":
                body = json.dumps(data, default=str).encode("utf-8")
            else:
                output = io.StringIO()
                writer = csv.DictWriter(output, fieldnames=list(data[0].keys()))
                writer.writeheader()
                writer.writerows(data)
                body = output.getvalue().encode("utf-8")

            client.put_object(
                Bucket=config["bucket"],
                Key=config["key"],
                Body=body,
            )
            return len(data)

        return await asyncio.get_event_loop().run_in_executor(None, _write)

    @classmethod
    def config_schema(cls) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "bucket": {"type": "string"},
                "key": {"type": "string"},
                "format": {"type": "string", "enum": ["csv", "json"]},
                "aws_access_key_id": {"type": "string"},
                "aws_secret_access_key": {"type": "string"},
                "region": {"type": "string", "default": "us-east-1"},
                "endpoint_url": {"type": "string"},
                "csv_delimiter": {"type": "string", "default": ","},
            },
            "required": ["bucket", "key"],
        }

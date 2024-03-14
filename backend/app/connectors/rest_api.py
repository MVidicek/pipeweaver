"""REST API source connector with pagination support."""

from __future__ import annotations

from typing import Any

from app.connectors.base import BaseConnector, register_connector


@register_connector("rest_api")
class RestAPIConnector(BaseConnector):
    """Fetch data from REST APIs with pagination, headers, and auth."""

    async def read(self, config: dict[str, Any]) -> list[dict[str, Any]]:
        """Fetch records from a REST API endpoint.

        Config:
            url: API endpoint URL
            method: HTTP method (default: GET)
            headers: dict of HTTP headers
            params: dict of query parameters
            auth_type: 'bearer', 'basic', or None
            auth_token: token for bearer auth
            auth_user / auth_password: credentials for basic auth
            pagination_type: 'offset', 'cursor', 'page', or None
            pagination_param: query param name for pagination (default: 'offset')
            pagination_cursor_path: JSON path to next cursor value
            page_size: records per page (default: 100)
            max_pages: maximum number of pages to fetch (default: 10)
            data_path: dot-separated path to data array in response (e.g. 'results')
        """
        import httpx

        url = config["url"]
        method = config.get("method", "GET").upper()
        headers = dict(config.get("headers", {}))
        params = dict(config.get("params", {}))

        # Auth
        auth_type = config.get("auth_type")
        if auth_type == "bearer":
            headers["Authorization"] = f"Bearer {config['auth_token']}"
        elif auth_type == "basic":
            import base64
            creds = base64.b64encode(
                f"{config['auth_user']}:{config['auth_password']}".encode()
            ).decode()
            headers["Authorization"] = f"Basic {creds}"

        page_size = config.get("page_size", 100)
        max_pages = config.get("max_pages", 10)
        timeout = config.get("timeout", 30)
        pagination_type = config.get("pagination_type")
        pagination_param = config.get("pagination_param", "offset")
        data_path = config.get("data_path")

        all_records: list[dict[str, Any]] = []

        async with httpx.AsyncClient(timeout=float(timeout)) as client:
            for page in range(max_pages):
                if pagination_type == "offset":
                    params[pagination_param] = page * page_size
                    params.setdefault("limit", page_size)
                elif pagination_type == "page":
                    params[pagination_param] = page + 1
                    params.setdefault("per_page", page_size)

                response = await client.request(
                    method, url, headers=headers, params=params
                )
                response.raise_for_status()
                body = response.json()

                # Extract data from response
                records = body
                if data_path:
                    for key in data_path.split("."):
                        if isinstance(records, dict):
                            records = records[key]
                        else:
                            break

                if not isinstance(records, list):
                    records = [records] if records else []

                all_records.extend(records)

                # Pagination termination
                if len(records) < page_size:
                    break

                if pagination_type == "cursor":
                    cursor_path = config.get("pagination_cursor_path", "next_cursor")
                    cursor_val = body
                    for key in cursor_path.split("."):
                        if isinstance(cursor_val, dict):
                            cursor_val = cursor_val.get(key)
                        else:
                            cursor_val = None
                            break
                    if not cursor_val:
                        break
                    params[pagination_param] = cursor_val

                if pagination_type is None:
                    break

        return all_records

    async def write(self, data: list[dict[str, Any]], config: dict[str, Any]) -> int:
        """POST records to a REST API endpoint.

        Config:
            url: API endpoint URL
            headers: dict of HTTP headers
            auth_type, auth_token: same as read
            batch: if True, POST all records in one request (default: False)
        """
        if not data:
            return 0

        import httpx

        url = config["url"]
        headers = dict(config.get("headers", {}))

        auth_type = config.get("auth_type")
        if auth_type == "bearer":
            headers["Authorization"] = f"Bearer {config['auth_token']}"

        batch = config.get("batch", False)

        timeout = config.get("timeout", 30)

        async with httpx.AsyncClient(timeout=float(timeout)) as client:
            if batch:
                response = await client.post(url, json=data, headers=headers)
                response.raise_for_status()
            else:
                for record in data:
                    response = await client.post(url, json=record, headers=headers)
                    response.raise_for_status()

        return len(data)

    @classmethod
    def config_schema(cls) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "url": {"type": "string"},
                "method": {"type": "string", "default": "GET"},
                "headers": {"type": "object"},
                "params": {"type": "object"},
                "auth_type": {"type": "string", "enum": ["bearer", "basic", ""]},
                "auth_token": {"type": "string"},
                "data_path": {"type": "string"},
                "pagination_type": {
                    "type": "string",
                    "enum": ["offset", "cursor", "page", ""],
                },
                "page_size": {"type": "integer", "default": 100},
                "max_pages": {"type": "integer", "default": 10},
                "timeout": {
                    "type": "integer",
                    "default": 30,
                    "description": "HTTP request timeout in seconds",
                },
            },
            "required": ["url"],
        }

# PipeWeaver

**Build, run, and monitor data pipelines visually. Like Airflow, but you can actually set it up in 5 minutes.**

PipeWeaver is a visual data pipeline builder with a drag-and-drop DAG editor, built-in connectors for common data sources, and real-time execution monitoring. It runs as a FastAPI backend with a Next.js frontend.

## Why PipeWeaver?

| Feature | PipeWeaver | Airflow | n8n | Prefect |
|---|---|---|---|---|
| Setup time | 5 min (docker compose) | 30+ min | 10 min | 15 min |
| Visual DAG editor | Drag-and-drop | YAML/Python | Drag-and-drop | Python SDK |
| Custom Python code | Per-node sandbox | Full DAGs | Limited | Full scripts |
| Cron scheduling | Built-in | Built-in | Built-in | Built-in |
| Real-time monitoring | SSE streaming | Polling | WebSocket | Polling |
| Self-contained | Single compose file | Multiple services | Single binary | Cloud or self-host |

PipeWeaver is designed for small-to-medium data workflows where you want a visual editor without the operational overhead of a full orchestration platform.

## Quick Start

```bash
git clone https://github.com/MVidicek/pipeweaver.git
cd pipeweaver
docker compose up
```

Open `http://localhost:3000`. The backend API runs on `http://localhost:8000`.

### Build a Pipeline in 2 Minutes

1. Click **New Pipeline**, name it "Customer Export".
2. Drag a **PostgreSQL** source onto the canvas. Configure it with your database credentials and a `SELECT * FROM customers WHERE active = true` query.
3. Drag a **Filter** transform and connect it. Set condition: `revenue > 1000`.
4. Drag a **CSV** sink and connect it. Set path: `/data/high_value_customers.csv`.
5. Click **Run**. Watch each node execute in real time.

### Development Setup (without Docker)

**Backend:**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## Screenshots

> Pipeline editor with drag-and-drop DAG builder

![Pipeline Editor](docs/screenshots/editor.png)

> Real-time run monitoring with per-node status

![Run Monitor](docs/screenshots/runs.png)

> Dashboard with pipeline overview

![Dashboard](docs/screenshots/dashboard.png)

## Connectors

| Connector | Source | Sink | Config |
|---|---|---|---|
| PostgreSQL | SELECT queries | INSERT/UPSERT/REPLACE | host, port, database, user, password |
| MySQL | SELECT queries | INSERT/UPSERT/REPLACE | host, port, database, user, password |
| REST API | GET with pagination | POST (single or batch) | url, headers, auth, pagination |
| AWS S3 | Read CSV/JSON objects | Write CSV/JSON objects | bucket, key, credentials |
| CSV File | Read local files | Write local files | path, delimiter, encoding |

## Transforms

### Filter
Keep rows matching conditions. Supports operators: `eq`, `neq`, `gt`, `gte`, `lt`, `lte`, `contains`, `not_contains`, `is_null`, `is_not_null`. Combine with AND/OR logic.

### Map
Rename columns, add computed columns (Python expressions evaluated per row), and drop columns.

### Aggregate
Group by one or more columns and apply aggregations: `sum`, `avg`, `min`, `max`, `count`.

### Join
Merge two data streams on a key column. Supports inner, left, right, and outer joins.

### Custom Python
Write arbitrary Python code. Your code receives `data` (a list of dicts) and must assign the result to `result`. Runs in a sandboxed environment with restricted builtins (no imports, no file access, no eval).

```python
# Example: add a computed field and filter
result = [
    {**row, "total": row["price"] * row["quantity"]}
    for row in data
    if row["status"] == "active"
]
```

## Architecture

```
                    +------------------+
                    |   Next.js 14     |
                    |   (Frontend)     |
                    |   Port 3000      |
                    +--------+---------+
                             |
                        HTTP / SSE
                             |
                    +--------+---------+
                    |   FastAPI        |
                    |   (Backend)      |
                    |   Port 8000      |
                    +--------+---------+
                             |
              +--------------+--------------+
              |              |              |
     +--------+---+  +------+------+  +----+-------+
     | SQLAlchemy |  | APScheduler |  | Connectors |
     | (async)    |  | (cron jobs) |  | (pg, s3..) |
     +--------+---+  +-------------+  +------------+
              |
     +--------+---+
     | PostgreSQL |
     | (or SQLite)|
     +------------+
```

**Execution flow:**
1. Pipeline DAG is validated (cycle detection, connectivity check).
2. Nodes are sorted into parallelizable execution layers.
3. Each layer runs concurrently. Source nodes fetch data, transforms process it, sinks write it.
4. Progress streams to the frontend via Server-Sent Events.
5. All node-level metrics (records processed, duration, errors) are recorded.

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/pipelines` | List all pipelines |
| POST | `/api/pipelines` | Create a pipeline |
| GET | `/api/pipelines/{id}` | Get pipeline details |
| PUT | `/api/pipelines/{id}` | Update a pipeline |
| DELETE | `/api/pipelines/{id}` | Delete a pipeline |
| POST | `/api/runs?pipeline_id={id}` | Trigger a run |
| GET | `/api/runs` | List runs |
| GET | `/api/runs/{id}` | Get run details |
| GET | `/api/runs/{id}/events` | SSE event stream |
| POST | `/api/runs/{id}/cancel` | Cancel a run |
| GET | `/api/connectors` | List connectors |
| POST | `/api/connectors` | Create a connector |
| GET | `/api/nodes/types` | Available node types |

## Tech Stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0 (async), APScheduler, Pydantic v2
- **Frontend:** Next.js 14, React Flow, Tailwind CSS, TypeScript
- **Database:** PostgreSQL (production), SQLite (development)
- **Infrastructure:** Docker Compose

## License

Apache License 2.0. See [LICENSE](LICENSE).

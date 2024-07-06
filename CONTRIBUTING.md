# Contributing to PipeWeaver

Thanks for your interest in contributing. Here's how to get started.

## Development Setup

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -e ".[dev]"
pytest
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Full Stack (Docker)

```bash
docker compose up
```

## Pull Requests

1. Fork the repo and create a branch from `main`.
2. Write tests for any new functionality.
3. Make sure `pytest` passes in `backend/` and `npm run build` succeeds in `frontend/`.
4. Open a PR with a clear description of what you changed and why.

## Code Style

- Python: formatted with ruff, type hints everywhere.
- TypeScript: strict mode, no `any` unless unavoidable.
- Commit messages: conventional commits (`feat:`, `fix:`, `docs:`, etc.).

## Reporting Issues

Open a GitHub issue with:
- What you expected to happen
- What actually happened
- Steps to reproduce
- Your environment (OS, Python/Node version)

## License

By contributing, you agree that your contributions will be licensed under the Apache License 2.0.

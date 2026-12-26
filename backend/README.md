# Backend — AI Builder Studio

FastAPI + Python 3.12 backend managed with [uv](https://docs.astral.sh/uv/).

## Commands

Run from `backend/`:

```bash
uv sync                         # install dependencies from uv.lock
uv run uvicorn backend.main:api --reload --port 8000   # start dev server
uv run pytest                   # run tests
uv add <package>                # add a runtime dependency
uv add --dev <package>          # add a dev dependency
```

Or use the root `Makefile` (`make setup`, `make backend`, `make test-backend`) from the repository root.

## Layout

```text
backend/
├── pyproject.toml        # project metadata, dependencies, tool config
├── uv.lock               # pinned dependency versions
├── .python-version       # Python version used by uv
├── .env.example          # documented environment variables (safe defaults)
├── src/backend/
│   ├── __init__.py
│   └── main.py           # FastAPI application entry point
└── tests/
    └── test_main.py
```

## Endpoints

| Method | Path | Description |
| ------ | ---- | ----------- |
| GET | `/` | Welcome message |
| GET | `/docs` | Interactive OpenAPI documentation |

# AI Builder Studio

A local, single-user learning application for building AI apps step by step —
from a terminal chatbot to a React + FastAPI workspace with LLMs, RAG, agents,
LangGraph workflows, and MCP.

## Architecture

```text
┌──────────────────────────────┐     HTTP / SSE     ┌──────────────────────────────┐
│ React + Vite (frontend/)     │  ───────────────→  │ FastAPI + Python (backend/)  │
│ http://localhost:5173        │  ←───────────────  │ http://localhost:8000        │
└──────────────────────────────┘                    └──────────────┬───────────────┘
                                                                   │
                                                  ┌────────────────┼───────────────┐
                                                  │ SQLite         │ Local vectors │
                                                  │ Chat / KB      │ Chunks        │
                                                  └────────────────┴───────────────┘
```

This is the target architecture from the learning backlog. The current baseline
contains the project scaffold: a minimal FastAPI app and a minimal React landing
shell.

## Prerequisites

- Python 3.12 and [uv](https://docs.astral.sh/uv/)
- Node.js 22.12+ (or 24 LTS) and npm

## Setup

```bash
make setup
```

Or install each app manually:

```bash
cd backend && uv sync
cd frontend && npm install
```

Optionally copy the example environment files and adjust them locally:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

`.env` files are git-ignored; `.env.example` files are tracked with safe
defaults.

## Run

Start both apps with one command:

```bash
make dev
```

Or run each app in its own terminal:

```bash
make backend    # http://localhost:8000 — API docs at http://localhost:8000/docs
make frontend   # http://localhost:5173
```

## Commands

| Command | What it does |
| ------- | ------------ |
| `make setup` | Install backend and frontend dependencies |
| `make dev` | Run backend and frontend together (Ctrl+C stops both) |
| `make backend` | Run the FastAPI dev server on port 8000 |
| `make frontend` | Run the Vite dev server on port 5173 |
| `make test` | Run backend and frontend tests |
| `make lint` | Lint the frontend |
| `make build` | Build the frontend for production |

Prefer running commands directly in each app? See
[`backend/README.md`](backend/README.md) and
[`frontend/README.md`](frontend/README.md).

## Folder map

```text
.
├── backend/                              # FastAPI API (Python 3.12, uv)
│   ├── src/backend/main.py               # FastAPI app entry point
│   ├── tests/                            # pytest tests
│   ├── pyproject.toml                    # dependencies and tool config
│   ├── uv.lock                           # pinned backend dependencies
│   ├── .env.example                      # documented backend env vars
│   └── README.md
├── frontend/                             # React UI (Vite, JavaScript, CSS)
│   ├── index.html                        # Vite entry HTML
│   ├── public/                           # static assets served as-is
│   ├── src/
│   │   ├── main.jsx                      # React entry point
│   │   ├── App.jsx                       # root component
│   │   ├── App.css
│   │   ├── index.css
│   │   ├── App.test.jsx                  # Vitest tests
│   │   └── test/setup.js
│   ├── vite.config.js                    # Vite + Vitest config
│   ├── package.json
│   ├── package-lock.json                 # pinned frontend dependencies
│   ├── .env.example                      # documented frontend env vars
│   └── README.md
├── Makefile                              # one-command setup/run/test tasks
├── .gitignore
└── AI_Builder_Studio_Learning_Backlog_*  # learning backlog documents
```

## Environment variables

| App | Variable | Safe local default | Notes |
| --- | -------- | ------------------ | ----- |
| backend | `APP_ENV` | `development` | Runtime environment name |
| backend | `DATABASE_URL` | `sqlite:///./data/app.db` | Local SQLite database |
| backend | `LLM_PROVIDER` | `mock` | `mock` works without an API key |
| backend | `LLM_API_KEY` | _(empty)_ | Secret — never commit a real value |
| backend | `LOG_LEVEL` | `INFO` | Logging verbosity |
| backend | `CORS_ORIGINS` | `http://localhost:5173` | Allowed frontend origin |
| frontend | `VITE_API_BASE_URL` | `http://localhost:8000` | Backend base URL |

## Troubleshooting

- **`uv: command not found`** — install uv:
  `curl -LsSf https://astral.sh/uv/install.sh | sh`, then reopen your terminal.
- **Wrong Python version** — uv reads `backend/.python-version` (3.12). Run
  `uv python install 3.12` if it is missing.
- **Port already in use** — check with `lsof -i :8000` or `lsof -i :5173`, stop
  the process, or run the server with another port (`--port` for uvicorn,
  `npm run dev -- --port 5174` for Vite).
- **Dependencies out of sync** — re-run `make setup` (or `uv sync` in `backend/`
  and `npm install` in `frontend/`).
- **A dev server fails to start** — run `make backend` and `make frontend`
  separately and read the underlying error; neither command hides failures.

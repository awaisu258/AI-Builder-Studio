# AI Builder Studio

A simple, working full-stack starter with a **FastAPI** backend and a **React + JavaScript (JSX)** frontend built with Vite.

The frontend includes a small live playground that checks API health and sends a request to FastAPI. In development, Vite proxies `/api` requests to the backend, so there is no CORS setup or hard-coded API host needed in the client.

## Project structure

```text
.
├── Makefile                 # One-command dev server and checks
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   └── main.py          # FastAPI app and routes
│   ├── tests/
│   │   └── test_main.py     # API tests
│   ├── pyproject.toml       # Dependencies, test, and lint config
│   └── uv.lock              # Locked backend dependencies
├── frontend/
│   ├── public/
│   │   └── favicon.svg
│   ├── src/
│   │   ├── api.js           # Fetch helpers
│   │   ├── App.jsx          # Main React screen
│   │   ├── App.css
│   │   ├── Generate.jsx
│   │   ├── index.css
│   │   └── main.jsx         # React entry point
│   ├── index.html
│   ├── package.json
│   └── vite.config.js       # Dev/preview proxy for /api
└── README.md
```

## Prerequisites

- Python 3.11+ and [uv](https://docs.astral.sh/uv/)
- Node.js 20.19+ (or 22.12+) and npm
- `make` (macOS/Linux)

## Quick start

Start everything with one command:

```bash
make dev
```
```markdown
# 1. Setup
docs = load_pdf("hr_handbook.pdf")
chunks = split_text(docs)
vector_store = Chroma.from_documents(chunks, embedding_model)
```

`make dev` installs missing dependencies, then runs FastAPI and Vite together with hot reload:

- App: http://localhost:5173
- API: http://localhost:8000
- Interactive docs (Swagger UI): http://localhost:8000/docs

Edit either `backend/app/` or `frontend/src/` and the running app updates automatically. Press `Ctrl+C` once to stop both servers. Run `make help` to see all targets.

To install dependencies only, run `make install`. If you prefer separate terminals, use the manual commands below.

**Terminal 1 — FastAPI**

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

- API: http://localhost:8000
- Interactive docs (Swagger UI): http://localhost:8000/docs

**Terminal 2 — React**

```bash
cd frontend
npm install
npm run dev
```

- App: http://localhost:5173

Open http://localhost:5173 and try the playground. The status pill in the header rechecks `GET /api/health` when clicked.

## API

| Method | Path | Description |
| ------ | ---- | ----------- |
| `GET` | `/api/health` | Returns `{"status": "ok"}`. |
| `GET` | `/api/hello?name=Ada` | Returns `{"message": "Hello, Ada!"}`. `name` is optional (defaults to `builder`), limited to 1–50 non-blank characters, and whitespace is normalized. |
| `GET` | `/docs` | Swagger UI. |
| `GET` | `/redoc` | ReDoc. |

Example:

```bash
curl http://localhost:8000/api/health
curl "http://localhost:8000/api/hello?name=Ada%20Lovelace"
```

## Commands

| Task | Make shortcut | Raw command |
| ---- | ------------- | ----------- |
| Run backend + frontend with hot reload | `make dev` | Two terminals (above) |
| Run backend only | `make dev-backend` | `cd backend && uv run uvicorn app.main:app --reload --port 8000` |
| Run frontend only | `make dev-frontend` | `cd frontend && npm run dev` |
| Install dependencies | `make install` | `cd backend && uv sync` + `cd frontend && npm install` |
| Backend tests | `make test` | `cd backend && uv run pytest` |
| Backend + frontend lint | `make lint` | `cd backend && uv run ruff check .` + `cd frontend && npm run lint` |
| Backend formatting | `make format` | `cd backend && uv run ruff format .` |
| Backend format check | `make format-check` | `cd backend && uv run ruff format --check .` |
| Frontend build | `make build` | `cd frontend && npm run build` |
| Everything (format, lint, tests, build) | `make check` | — |
| Preview the production build | — | `cd frontend && npm run preview` |

`npm run preview` serves the built frontend on http://localhost:4173 and proxies `/api` to the backend on port 8000, so start the backend first.

## Configuration

| Variable | Where | Default | Purpose |
| -------- | ----- | ------- | ------- |
| `CORS_ORIGINS` | Backend environment | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated origins allowed to call the API directly (the dev proxy does not need CORS). |
| `VITE_API_DOCS_URL` | Frontend build-time environment | `http://localhost:8000/docs` | Target of the “API docs” link in the playground. |

If your backend runs on a different host or port, update the proxy target in `frontend/vite.config.js`.

## Production notes

- Build the frontend with `npm run build`; static output is written to `frontend/dist`.
- Serve `frontend/dist` from any static host and route `/api/*` to the FastAPI server (or set up an equivalent reverse proxy).
- Start FastAPI without `--reload`, for example: `uv run uvicorn app.main:app --host 0.0.0.0 --port 8000`.

# ATLAS — Multi-Tenant Document RAG & Knowledge Platform

Atlas is a full-stack, multi-tenant **Document Retrieval-Augmented Generation (RAG)** platform built with **FastAPI**, **PostgreSQL + `pgvector`**, **Celery + Redis**, **MinIO (S3)**, **Google Gemini**, and **Next.js 14**.

Teams can organize work into Organizations, Workspaces, and Projects with role-based access control (RBAC), upload documentation across multiple file formats, run hybrid semantic + keyword search, and ask questions to receive **streamed answers with exact source, page, and line-range citations**.

---

## Key Features

- **Multi-Tenant RBAC Hierarchy:** `Organization → Workspace → Project` isolation with `owner`, `admin`, `member`, and `viewer` permission levels enforced via FastAPI dependencies (`get_current_user`, `require_role`).
- **JWT Authentication:** Stateless access tokens and refresh-token rotation using `PyJWT` and `bcrypt`.
- **Async Multi-Format Document Ingestion:** Upload `.pdf`, `.docx`, `.xlsx`, `.csv`, `.html`, `.md`, `.txt`, `.json`, and `.yaml` files to **MinIO** (S3-compatible) and process them asynchronously with **Celery + Redis**.
- **Line & Page Provenance Chunking:** `tiktoken`-aware sliding-window chunking (`chunk_size=450`, `chunk_overlap=64`) that preserves page numbers and 1-based line ranges.
- **Hybrid Search + Reciprocal Rank Fusion (RRF):** Combines **pgvector HNSW** cosine similarity (`gemini-embedding-001`, 768 dims) with **PostgreSQL `tsvector` GIN** full-text search (`websearch_to_tsquery` + `ts_rank_cd`), fused via RRF ($k=60$).
- **Streaming Cited RAG Chat:** Real-time **Server-Sent Events (SSE)** responses streamed from **Google Gemini** (`gemini-3.5-flash-lite`), persisting `ChatSession`, `Message`, and expandable `Citation` records.
- **Modern Next.js 14 UI:** App Router + TypeScript + Tailwind CSS + TanStack React Query + Zustand, with automatic JWT refresh interceptors and live ingestion status polling.

---

## Architecture

```text
Next.js 14 (:3000) ──(/api/v1/*)──> FastAPI (:8000)
                                       ├── MinIO (:9000)         [Raw file storage]
                                       ├── Redis (:6379)         [Celery broker]
                                       │     └── Celery Worker   [Parse → Chunk → Embed]
                                       └── PostgreSQL 16 (:5432) [Relational + pgvector HNSW + FTS GIN]
                                             └── Google Gemini   [gemini-embedding-001 & gemini-3.5-flash-lite]
```

---

## Repository Structure

```text
atlas/
├── .github/workflows/ci.yml      # GitHub Actions CI (ruff, pytest, Next.js lint/build/tsc)
├── docker-compose.yml            # Local infra (pgvector, redis, minio) + optional `full` profile
├── .env.example                  # Documented environment variable template
├── ATLAS_DOCUMENTATION.md        # Architecture & implementation reference
├── process.md                    # High-level build walkthrough
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── alembic.ini & alembic/    # Async Alembic migrations (schema + HNSW/GIN hybrid indexes)
│   ├── app/
│   │   ├── main.py               # FastAPI app, CORS, /health
│   │   ├── core/                 # Config, security (bcrypt/JWT), async & sync DB, Celery, logging
│   │   ├── models/               # SQLAlchemy ORM models (User, Org, Workspace, Project, Source, Document, Chunk, Chat)
│   │   ├── schemas/              # Pydantic v2 request/response contracts
│   │   ├── api/                  # JWT/RBAC deps + /api/v1 endpoints
│   │   ├── services/             # Parsers, chunker, Gemini embedder & streaming LLM, hybrid retrieval, S3/MinIO
│   │   └── workers/              # Celery ingestion & re-embedding tasks
│   └── tests/                    # Pytest integration & unit tests
└── frontend/
    ├── Dockerfile
    ├── app/                      # Next.js App Router pages (/login, /register, /dashboard, /projects/[id], /chat)
    ├── components/               # React Query provider + ProjectRagWorkspace (Sources, Search, Chat)
    ├── lib/                      # Axios + JWT refresh interceptors, SSE chat client, token storage
    └── store/                    # Zustand app state
```

---

## API Overview

| Prefix | Endpoints |
| :--- | :--- |
| `/health` | `GET /health` |
| `/api/v1/auth` | `POST /register`, `POST /login`, `POST /refresh` |
| `/api/v1/users` | `GET /me` |
| `/api/v1/organizations` | `GET/POST /`, `GET/PATCH/DELETE /{id}`, member & role management |
| `/api/v1/workspaces` | `GET/POST /`, `GET/PATCH/DELETE /{id}` |
| `/api/v1/projects` | `GET/POST /`, `GET/PATCH/DELETE /{id}` |
| `/api/v1/documents` | `POST /upload`, `GET /sources`, `GET/DELETE /sources/{id}`, `POST /sources/{id}/reprocess` |
| `/api/v1/search` | `POST /` (hybrid pgvector + FTS RRF search) |
| `/api/v1/chat` | `POST /` (SSE streaming RAG), `GET /sessions`, `GET /sessions/{id}/messages`, `DELETE /sessions/{id}` |

---

## Quick Start (Hybrid Local Development)

### Prerequisites
- Docker Desktop (for PostgreSQL + `pgvector`, Redis, and MinIO)
- Python 3.12+
- Node.js 20+
- A Google Gemini API key (works on the Google AI Studio Free Tier)

### 1. Configure Environment
```powershell
Copy-Item .env.example .env
```
Edit `.env` and set `GOOGLE_API_KEY` and a strong `SECRET_KEY`.

### 2. Start Infrastructure Services (`db`, `redis`, `minio`)
```powershell
docker compose up -d
```

### 3. Set Up & Run Backend + Celery Worker
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r backend\requirements.txt

cd backend
..\.venv\Scripts\alembic.exe upgrade head

# Terminal 1 — FastAPI API (:8000)
..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000

# Terminal 2 — Celery Worker
..\.venv\Scripts\celery.exe -A app.core.celery_app.celery_app worker --loglevel=info --pool=solo
```
Swagger UI: `http://localhost:8000/docs`

### 4. Run Frontend UI
```powershell
# Terminal 3 — Next.js (:3000)
cd frontend
npm install
npm run dev
```
- Web App: `http://localhost:3000`
- MinIO Console: `http://localhost:9001` (`minioadmin` / `minioadmin`)

### Optional: Full-Stack Docker Mode
```powershell
docker compose --profile full up --build
```

---

## Running Tests & Checks

```powershell
# Backend tests
cd backend
..\.venv\Scripts\pytest.exe -v

# Frontend lint, build & type-check
cd frontend
npm run lint
npm run build
npx tsc --noEmit
```

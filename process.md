# How Atlas Phase 0 Was Built (High-Level Process)

This document summarizes the high-level build process used to set up **Atlas** from an empty scaffold through **Phase 0 (Foundation)**.

---

 How to Run Locally Right Now                                                                                                        • Backend API: cd backend; ..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000 (Swagger: http://localhost:8000/docs)
  • Frontend UI: cd frontend; npm run dev (http://localhost:3000)                                                                
                                                                    
## 1. Architecture & Stack Decisions
Before writing code, the target setup was aligned around:
- **Hybrid Development Mode:** Infrastructure services (**PostgreSQL + `pgvector`**, **Redis**, **MinIO**) run in Docker Compose, while **FastAPI**, **Celery**, and **Next.js** run locally for fast hot-reload (with full-stack Docker profiles kept ready for production).
- **AI Provider:** **Google Gemini** (`google-genai` / `langchain-google-genai`) selected as the primary LLM and embeddings provider behind a swappable `services/` layer.
- **Phase-by-Phase Delivery:** Start with a full **Phase 0** foundation (Auth, RBAC, multi-tenant CRUD, DB migrations, and UI) before building Document RAG in Phase 1.

---

## 2. Step-by-Step Build Process

### Step 1 — Project & Infrastructure Scaffolding
- Set up root configuration files (`docker-compose.yml`, `.env.example`, `.env`, `.gitignore`, `README.md`, and CI workflow `.github/workflows/ci.yml`).
- Configured Docker Compose services for `db` (`pgvector/pgvector:pg16`), `redis` (`redis:7-alpine`), and `minio` (`pgsty/minio:latest`).

### Step 2 — Backend Core & Dependencies
- Defined Python dependencies in `backend/requirements.txt` and installed them into `.venv`.
- Built cross-cutting infrastructure in `backend/app/core/`:
  - Environment-driven settings (`config.py`)
  - Password hashing (`bcrypt`) and JWT issue/verify (`security.py`)
  - Async SQLAlchemy engine & session dependency (`database.py`)
  - Celery worker config (`celery_app.py`) and structured logging (`logging.py`)

### Step 3 — Database Models & Migrations
- Created all core SQLAlchemy ORM models in `backend/app/models/` covering multi-tenancy (`User`, `Organization`, `OrganizationMember`, `Workspace`, `Project`) and placeholders for later phases (`Source`, `Document`, `Chunk`, `CodeEntity`, `CodeRelationship`, `ChatSession`, `Message`, `Citation`, `AgentRun`, `EvalCase`).
- Configured async Alembic (`backend/alembic/env.py`) to enable the `pgvector` extension and auto-generate migrations from `Base.metadata`.

### Step 4 — Phase 0 Business Logic, RBAC & API Routes
- Implemented `auth_service.py` (registration creates a user, default organization, and `OWNER` membership in one transaction; login and refresh rotate JWTs) and `storage_service.py` (S3/MinIO wrapper).
- Implemented JWT authentication (`get_current_user`) and role-based access control (`require_role`, `verify_org_membership`) in `backend/app/api/deps.py`.
- Wired active `/api/v1` endpoints (`auth`, `users`, `organizations`, `workspaces`, `projects`) and left future-phase routes (`documents`, `search`, `chat`, `github`, `code`, `agent`, `analytics`, `eval`) as `501` stubs.

### Step 5 — Database Migration & Backend Verification
- Started Docker infra containers (`atlas-db`, `atlas-redis`, `atlas-minio`) and waited for healthy checks.
- Generated and applied the initial Alembic migration (`init schema`) to PostgreSQL.
- Verified backend behavior with both isolated async `pytest` tests (`4 passed, 1 skipped`) and a live end-to-end smoke test against PostgreSQL.

### Step 6 — Next.js Frontend Shell & Auth/Dashboard Flow
- Scaffolded the Next.js 14 (App Router, TypeScript, Tailwind CSS) app in `frontend/` with `/api/*` proxying to FastAPI.
- Added token management (`lib/auth.ts`), Axios request/refresh-token interceptors (`lib/api.ts`), and Zustand state (`store/useAppStore.ts`).
- Built `/login`, `/register`, a protected `(dashboard)` layout, the `/dashboard` Organization/Workspace/Project CRUD view, and `/projects/[id]` tab shells.
- Verified with `tsc --noEmit`, `next lint`, and `next build`.

---

## 3. Resulting Flow
```text
User (Next.js UI)
  └─> /api/v1/* (Next.js proxy -> FastAPI)
        ├─> JWT Auth + RBAC Check (deps.py)
        ├─> Business Logic (services/)
        └─> PostgreSQL + pgvector (Docker)
```

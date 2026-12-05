# ATLAS — Project Documentation

**AI-Powered Developer Knowledge & Code Intelligence Platform**
Status as of this document: **Phase 0 + Phase 1 (Multi-Tenant Document RAG Platform) complete and verified.** (Project scoped and finalized at Phase 1; Phases 2–5 intentionally omitted.)

This document is the single source of truth for where the project currently
stands, what every file/folder is for, and exactly what to build next, in
order. Keep it updated as you complete each phase.

---

## 1. Project Vision (recap)

Atlas is a web platform where a developer can upload documentation, connect
GitHub repositories, and get context-aware, cited, natural-language answers
about a codebase — via hybrid search, RAG, and a multi-step tool-calling AI
agent. It is explicitly **not** a ChatGPT wrapper: the portfolio value comes
from the retrieval architecture, the agent loop, the RBAC/multi-tenancy
model, and the evaluation harness, not from the LLM call itself.

---

## 2. Current State

- **Architecture & Decisions Locked In:**
  - **Infrastructure:** Docker Compose infra (`pgvector/pgvector:pg16`, `redis:7-alpine`, `minio`) for local development, with FastAPI/Celery/Next.js running locally for fast hot-reload (full-stack containers available via `docker compose --profile full up --build`).
  - **AI Provider:** Google Gemini (`google-genai` / `langchain-google-genai`) behind provider-agnostic interfaces in `backend/app/services/`.
- **Phase 0 Implemented & Verified:**
  - Full backend & frontend project structure scaffolded (`backend/`, `frontend/`, `docker-compose.yml`, `.env.example`, `.env`, `README.md`, `.github/workflows/ci.yml`).
  - Docker Compose infra running & healthy (`atlas-db` `pgvector/pgvector:pg16`, `atlas-redis` `redis:7-alpine`, `atlas-minio` `pgsty/minio:latest`).
  - All 11 SQLAlchemy ORM model modules + Alembic initial migration (`83432835b08a_init_schema.py`) applied to PostgreSQL (`pgvector` extension + 18 app tables + `alembic_version`).
  - Auth (`register`, `login`, `refresh`, bcrypt + PyJWT), `/users/me`, RBAC (`require_role`, `verify_org_membership`), and Organization/Membership/Workspace/Project CRUD endpoints implemented and live smoke-tested against PostgreSQL.
  - Backend tests (`pytest -v`): `7 passed` covering Phase 0 (Auth, RBAC, Org/Workspace/Project CRUD) and Phase 1 (Parsers, Chunker, RRF, Upload, Hybrid Search, SSE Chat).
  - Next.js 14 frontend (`login`, `register`, `dashboard`, `projects/[id]`, `chat`): `tsc --noEmit`, `next lint`, and `next build` all passed cleanly.
- **Phase 1 Implemented & Verified (Project Complete):**
  - Alembic hybrid-search migration (`246fcd818cab_add_hybrid_search_indexes.py`): added `content_tsv` generated `tsvector` column + `GIN` index + `pgvector` `HNSW` index on `chunks`.
  - Multi-format document parser (`document_parser_service.py`): PDF, Markdown, TXT, HTML, DOCX, XLSX, CSV, JSON, YAML.
  - Token-aware prose chunker (`chunking_service.py`): `tiktoken` sliding window with overlap preserving line & page provenance.
  - Google Gemini services (`embedding_service.py`, `llm_service.py`): `gemini-embedding-001` (768 dims) and `gemini-3.5-flash-lite` async streaming.
  - Celery ingestion & re-embedding workers (`tasks_documents.py`, `tasks_embeddings.py`) + MinIO object storage (`storage_service.py`).
  - Hybrid retrieval (`retrieval_service.py`): pgvector cosine + PostgreSQL `websearch_to_tsquery` fused with Reciprocal Rank Fusion (RRF).
  - APIs (`documents.py`, `search.py`, `chat.py`) + polished Next.js UI (`ProjectRagWorkspace`: file upload with status polling, hybrid search results, and SSE streaming Gemini chat with expandable citations).
  - Live PostgreSQL + MinIO end-to-end smoke test passed (`LIVE_POSTGRES_MINIO_RAG_SMOKE_OK`).
---

## 3. Full Folder Structure

```
atlas/
├── README.md                       High-level pitch, setup, deployment plan
├── docker-compose.yml               Local stack: db, redis, minio, backend, worker, frontend
├── .env.example                     All required environment variables, documented
├── .gitignore
├── .github/
│   └── workflows/
│       └── ci.yml                   CI: lint + type-check + pytest + docker build, on push/PR to main
│
├── backend/                         FastAPI application
│   ├── Dockerfile
│   ├── requirements.txt             Pinned Python dependencies
│   ├── pytest.ini                   asyncio_mode=auto, testpaths=tests
│   ├── alembic.ini                  Migration tool config (points at DATABASE_URL from settings)
│   ├── alembic/
│   │   ├── env.py                   Autogenerate environment; imports Base.metadata
│   │   ├── script.py.mako           Migration file template
│   │   └── versions/                (empty — no migrations generated yet)
│   │
│   ├── app/
│   │   ├── main.py                  FastAPI app instance, CORS, mounts api_router, /health
│   │   │
│   │   ├── core/                    Cross-cutting infrastructure
│   │   │   ├── config.py            Settings (env-driven): DB, Redis, S3, GitHub OAuth, LLM provider, CORS
│   │   │   ├── security.py          Password hashing (bcrypt) + JWT issue/verify
│   │   │   ├── database.py          Async SQLAlchemy engine + get_db() dependency
│   │   │   ├── celery_app.py        Celery app instance, task autodiscovery
│   │   │   └── logging.py           structlog setup (JSON in prod, console in dev)
│   │   │
│   │   ├── models/                  SQLAlchemy ORM models — THE DATA DESIGN
│   │   │   ├── base.py              Declarative Base + UUIDPKMixin + TimestampMixin
│   │   │   ├── user.py              User, OrganizationMember, Role enum (owner/admin/member/viewer)
│   │   │   ├── organization.py      Organization (tenant boundary)
│   │   │   ├── workspace.py         Workspace (groups Projects within an Org)
│   │   │   ├── project.py           Project (the unit a dev works in)
│   │   │   ├── source.py            Source (document | github_repo), IndexStatus enum
│   │   │   ├── document.py          Document (one file within a Source)
│   │   │   ├── chunk.py             Chunk — retrieval unit, pgvector `embedding` column, line/page provenance
│   │   │   ├── code_entity.py       CodeEntity + CodeRelationship (Phase 2 code graph)
│   │   │   ├── chat.py              ChatSession, Message, Citation
│   │   │   ├── agent.py             AgentRun, AgentStep (Phase 3 tool-call traces)
│   │   │   └── eval.py              EvalCase, EvalRun, EvalResult (Phase 5 quality harness)
│   │   │
│   │   ├── schemas/                 Pydantic request/response contracts
│   │   │   ├── auth.py, user.py, project.py, document.py, chat.py, agent.py
│   │   │
│   │   ├── api/
│   │   │   ├── deps.py              get_current_user (JWT decode), require_role() RBAC factory (stub)
│   │   │   └── v1/
│   │   │       ├── router.py        Aggregates all endpoint routers
│   │   │       └── endpoints/       One file per resource:
│   │   │           ├── auth.py           register / login / refresh / GitHub OAuth
│   │   │           ├── users.py          GET /users/me
│   │   │           ├── organizations.py  org CRUD + membership/role management
│   │   │           ├── workspaces.py     workspace CRUD
│   │   │           ├── projects.py       project CRUD
│   │   │           ├── documents.py      file upload, source status, source list/delete
│   │   │           ├── search.py         standalone hybrid search + symbol search
│   │   │           ├── chat.py           SSE streaming chat, session/message history
│   │   │           ├── github.py         list repos, connect repo, resync
│   │   │           ├── code.py           code entity lookup + relationship traversal
│   │   │           ├── agent.py          agent run inspection
│   │   │           ├── analytics.py      usage/latency/top-queries
│   │   │           └── eval.py           eval case + eval run management
│   │   │
│   │   ├── services/                 Business logic (the part you'll write most of)
│   │   │   ├── auth_service.py         register/authenticate/issue_tokens
│   │   │   ├── storage_service.py      boto3 S3/MinIO wrapper (upload/download/presign)
│   │   │   ├── embedding_service.py    provider-agnostic embed_texts/embed_query
│   │   │   ├── llm_service.py          provider-agnostic streaming chat completion + tool calling
│   │   │   ├── chunking_service.py     chunk_prose (sliding window) / chunk_code (AST-boundary)
│   │   │   ├── retrieval_service.py    hybrid_search (vector + BM25 + Reciprocal Rank Fusion)
│   │   │   ├── code_parser_service.py  tree-sitter AST parsing → CodeEntity/CodeRelationship
│   │   │   ├── github_service.py       list_user_repos / clone_repository / diff_changed_files
│   │   │   ├── agent_service.py        the multi-step tool-calling agent loop + TOOL_SPECS
│   │   │   └── eval_service.py         run_evaluation (precision/recall + LLM-as-judge scoring)
│   │   │
│   │   └── workers/                  Celery background tasks
│   │       ├── tasks_documents.py      process_document (parse → chunk → embed → index)
│   │       ├── tasks_embeddings.py     reembed_chunks (model migration / retry path)
│   │       └── tasks_github.py         sync_repository (clone/diff → dispatch per-file ingestion)
│   │
│   └── tests/
│       ├── conftest.py               httpx.AsyncClient fixture wired to the FastAPI app
│       ├── test_auth.py              health check (passing) + register→login (skipped, pending impl)
│       └── test_documents.py         upload pipeline test (skipped, pending impl)
│
└── frontend/                        Next.js 14 (App Router) + TypeScript + Tailwind
    ├── Dockerfile
    ├── package.json                 next, react-query, zustand, axios, lucide-react, playwright
    ├── tsconfig.json, next.config.js (proxies /api/* to backend), tailwind.config.ts, postcss.config.js
    ├── .eslintrc.json
    ├── app/
    │   ├── layout.tsx                Root HTML shell + metadata
    │   ├── page.tsx                  Landing page
    │   ├── globals.css               Tailwind + CSS variables
    │   ├── (auth)/
    │   │   ├── login/page.tsx        Login form shell (no logic yet)
    │   │   └── register/page.tsx     Register form shell (no logic yet)
    │   └── (dashboard)/
    │       ├── dashboard/page.tsx    Project list shell
    │       ├── projects/[id]/page.tsx Project detail shell (Sources/Search/Chat/Analytics tabs planned)
    │       ├── chat/page.tsx         Chat UI shell
    │       └── analytics/page.tsx    Analytics dashboard shell
    ├── lib/
    │   ├── api.ts                    axios instance + login()/listProjects() (interceptors TODO)
    │   └── auth.ts                   Token storage strategy notes (empty — TODO)
    ├── store/
    │   └── useAppStore.ts            Zustand store: activeProjectId
    └── components/ui/                (empty — shadcn/ui components go here)
```

**Total: 96 tracked files** (backend: ~70 incl. tests/migrations config; frontend: ~26).

---

## 4. Data Model Summary

```
Organization (tenant root)
 └─ OrganizationMember (User × Role: owner/admin/member/viewer)
 └─ Workspace
     └─ Project
         └─ Source (type: document | github_repo; status: pending/processing/ready/failed)
             └─ Document (one file)
                 └─ Chunk (retrieval unit: content + pgvector embedding + line/page provenance)
                 └─ CodeEntity (file/class/function/method, via tree-sitter)
                     └─ CodeRelationship (calls/imports/inherits/defines/references)

Project
 └─ ChatSession
     └─ Message (role: user/assistant/system; token + latency tracking)
         └─ Citation (→ Chunk, with relevance_score)
         └─ AgentRun (status: running/completed/failed)
             └─ AgentStep (tool_name, tool_input, tool_output, reasoning)

Project
 └─ EvalCase (question, expected_answer, expected_source_chunk_ids)
 └─ EvalRun (status, pipeline_config snapshot)
     └─ EvalResult (precision, recall, faithfulness_score, relevance_score, latency)
```

---

## 5. API Surface (all routes exist; all return `501` until implemented)

| Prefix | Endpoints |
|---|---|
| `/api/v1/auth` | POST `/register`, POST `/login`, POST `/refresh`, GET `/github/login`, GET `/github/callback` |
| `/api/v1/users` | GET `/me` |
| `/api/v1/organizations` | GET/POST `/`, POST `/{id}/members`, PATCH/DELETE `/{id}/members/{user_id}` |
| `/api/v1/workspaces` | GET/POST `/` |
| `/api/v1/projects` | GET/POST `/`, GET/DELETE `/{id}` |
| `/api/v1/documents` | POST `/upload`, GET `/sources`, GET/DELETE `/sources/{id}` |
| `/api/v1/search` | POST `/` (hybrid search), GET `/symbols` |
| `/api/v1/chat` | POST `/` (SSE stream), GET `/sessions`, GET `/sessions/{id}/messages` |
| `/api/v1/github` | GET `/repos`, POST `/repos/connect`, POST `/repos/{id}/resync` |
| `/api/v1/code` | GET `/entities/{id}`, GET `/entities/{id}/relationships`, GET `/entities/{id}/callers` |
| `/api/v1/agent` | GET `/runs/{id}`, GET `/runs` |
| `/api/v1/analytics` | GET `/usage`, GET `/latency`, GET `/top-queries` |
| `/api/v1/eval` | POST `/cases`, POST `/runs`, GET `/runs/{id}` |
| — | GET `/health` (liveness probe, implemented and passing) |

---

## 6. How to Run What Exists Today

```bash
cp .env.example .env      # fill in ANTHROPIC_API_KEY or OPENAI_API_KEY
docker compose up --build
```

- Backend: `http://localhost:8000/docs` — every route is browsable in Swagger UI right now (all will 501 except `/health`)
- Frontend: `http://localhost:3000` — pages render with placeholder content, no live data
- MinIO console: `http://localhost:9001` (minioadmin/minioadmin)

Run the backend test suite:
```bash
cd backend && pytest -v
```
Expected: 1 pass (`test_health_check`), 2 skipped (pending implementation).

---

## 7. Next Steps — Build Order

Work top-to-bottom. Each phase is a vertical slice that ends in something
demoable. Don't start Phase 2 until Phase 1 actually works end-to-end.

### Phase 0 — Foundation (auth + RBAC + org/workspace/project CRUD)
1. `app/services/auth_service.py`: implement `register_user` (uniqueness check, `hash_password`, create `User` + default `Organization` + `OrganizationMember(role=OWNER)` in one transaction) and `authenticate`.
2. `app/api/v1/endpoints/auth.py`: wire `register`/`login`/`refresh` to `auth_service` + `core.security` token functions; remove the `501`s.
3. `app/api/deps.py`: finish `require_role()` — resolve the relevant `organization_id` from the request path/body, query `OrganizationMember`, compare against `_ROLE_RANK`.
4. Implement `organizations.py`, `workspaces.py`, `projects.py` endpoints (straightforward CRUD against the models — no AI involved).
5. Generate the first migration: `cd backend && alembic revision --autogenerate -m "init schema" && alembic upgrade head`. **Note:** you'll need to import every model module in `alembic/env.py` (there's a `TODO` comment marking exactly where) so autogenerate sees all tables.
6. Un-skip `tests/test_auth.py` and make it pass for real.
7. Frontend: wire `lib/api.ts` request/response interceptors, build the login/register forms, add a route guard for `(dashboard)` pages.

**Done when:** you can register, log in, create an org/workspace/project, and see it in the dashboard UI.

### Phase 1 — Document RAG (the core value proposition)
1. `app/services/storage_service.py` — already implemented (boto3/MinIO); just point `.env` at your MinIO/S3 creds.
2. `app/api/v1/endpoints/documents.py` → `upload_document`: save the file via `storage_service`, create `Document` row, enqueue `workers.tasks_documents.process_document.delay(document_id)`.
3. `app/services/chunking_service.py`: implement `chunk_prose` with `tiktoken` (sliding window + overlap, tracking line numbers).
4. `app/services/embedding_service.py`: implement `embed_texts` against your chosen provider (OpenAI `text-embedding-3-large`, or a local `sentence-transformers` model if you want zero API cost — just update `EMBEDDING_DIM` in `.env` to match).
5. `app/workers/tasks_documents.py`: implement the full pipeline (parse by mime type using `pypdf`/`python-docx`/raw read → chunk → embed → bulk-insert `Chunk` rows → flip `Source.status`).
6. Add the raw-SQL migration for hybrid search support (documented inline in `models/chunk.py`): generated `tsvector` column + GIN index + HNSW index on `embedding`.
7. `app/services/retrieval_service.py`: implement `hybrid_search` (vector similarity query + full-text query + `reciprocal_rank_fusion`, which is already implemented for you).
8. `app/api/v1/endpoints/chat.py`: implement the SSE loop — retrieve context via `retrieval_service`, stream a completion via `llm_service.stream_completion`, persist `Message` + `Citation` rows.
9. `app/services/llm_service.py`: implement `stream_completion` for your chosen provider (Anthropic Messages API or OpenAI, matching `settings.LLM_PROVIDER`).
10. Frontend: build the file upload UI on the project page, and the chat UI (message list, streaming render, citation chips) on `/chat`.

**Done when:** you can upload a PDF, ask a question about it, and get a streamed, cited answer.

### Phase 2 — Code Intelligence
1. `app/services/github_service.py`: implement `list_user_repos`, `clone_repository`, `diff_changed_files` against the GitHub REST API.
2. `app/api/v1/endpoints/github.py` + `app/workers/tasks_github.py`: wire OAuth connect → `sync_repository` → per-file `process_document` dispatch.
3. `app/services/code_parser_service.py`: implement `parse_file` using `tree-sitter` for at least Python (extend to more languages after it works for one).
4. Extend `chunking_service.chunk_code` to chunk along function/class boundaries using the parser output.
5. `app/api/v1/endpoints/code.py`: implement symbol/entity/relationship lookups.
6. Frontend: add a "Connect GitHub repo" flow and a simple code-graph view.

**Done when:** you can connect a real GitHub repo and ask "what does function X do" with a correct, cited answer.

### Phase 3 — Multi-Step Agent
1. `app/services/agent_service.py`: implement `run_agent` — the tool-calling loop described in the docstring (send goal + `TOOL_SPECS` to `llm_service`, execute requested tools, persist `AgentStep` rows, cap at `max_steps`).
2. Wire `search_docs`/`search_code`/`get_symbol`/`get_relationships`/`read_file` tool implementations to the services already built in Phases 1–2.
3. `app/api/v1/endpoints/chat.py`: when `use_agent=true`, delegate to `agent_service.run_agent` and stream step events.
4. Frontend: render the agent's step-by-step trace (tool name + input + output) below the final answer.

**Done when:** a multi-hop question ("which functions call the thing that reads config.yaml, and are any of them untested?") gets correctly investigated across multiple tool calls.

### Phase 4 — Platform Features
1. `app/api/v1/endpoints/analytics.py`: implement usage/latency/top-query aggregation queries against `Message`.
2. Build the admin UI: org member list with role management, usage charts (recharts).

### Phase 5 — Evaluation & Hardening
1. `app/services/eval_service.py`: implement `run_evaluation` (run each `EvalCase` through the real pipeline, compute precision/recall against `expected_source_chunk_ids`, call the LLM as a judge for faithfulness/relevance).
2. Seed a small golden dataset (10–20 `EvalCase` rows) for your own test project.
3. Add load testing (e.g. `locust`) against `/chat` and `/search`.
4. Add Sentry (DSN already in `config.py`) and confirm structured logs are useful.
5. Deploy: Neon (Postgres+pgvector) + Upstash (Redis) + Render (backend/worker) + Vercel (frontend) + Cloudflare R2 (storage) — all free tier, details in `README.md`.

**Done when:** you have a dashboard showing retrieval precision/recall and faithfulness scores over time, and the app is live on a public URL.

---

## 8. Conventions to Keep Following

- Never call a vendor SDK (OpenAI/Anthropic/GitHub/boto3) outside the `services/` layer — endpoints and workers should only import from `services/`.
- Every new external dependency (URL, key, model name) goes in `core/config.py`, not hardcoded.
- Any operation that calls an LLM or an external API must be a Celery task or a streamed response — never a blocking synchronous call inside a normal request handler.
- Every model change needs an Alembic migration (`alembic revision --autogenerate -m "..."`) — don't hand-edit the schema.
- Keep `NotImplementedError`/`501` stubs removed only when the real logic is actually tested, not just written.

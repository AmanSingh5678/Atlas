# How Atlas Was Built (High-Level Process)

This document summarizes the high-level build process used to deliver **Atlas** across **Phase 0 (Foundation)** and **Phase 1 (Document RAG)**.

---

## 1. Architecture & Stack Decisions
- **Hybrid Development Mode:** Infrastructure services (**PostgreSQL + `pgvector`**, **Redis**, **MinIO**) run in Docker Compose, while **FastAPI**, **Celery**, and **Next.js** run locally for fast hot-reload (full-stack Docker profile also included).
- **AI Provider:** **Google Gemini** (`google-genai`) used for document/query embeddings (`gemini-embedding-001`) and streaming RAG responses (`gemini-3.5-flash-lite`).
- **Final Scope:** Completed at **Phase 1 (Document RAG)** with a polished UI (Phase 2–5 roadmap placeholders removed).

---

## 2. Phase 0 — Foundation
1. **Project & Docker Infra:** Set up `docker-compose.yml` (`pgvector:pg16`, `redis`, `minio`), `.env.example`, `.env`, `README.md`, and CI workflow.
2. **Backend Core & Models:** Built `app/core/` (`config`, `security`, `database`, `celery_app`, `logging`), all SQLAlchemy ORM models, and the initial Alembic migration.
3. **Auth, RBAC & CRUD APIs:** Implemented JWT auth (`register`, `login`, `refresh`), `require_role` RBAC, and Organization/Workspace/Project CRUD endpoints.
4. **Frontend Shell:** Scaffolded Next.js 14 App Router with Axios JWT/refresh interceptors, `/login`, `/register`, protected layout, and `/dashboard`.

---

## 3. Phase 1 — Document RAG Pipeline
1. **Hybrid Search DB Migration:** Added `content_tsv` generated `tsvector` column + `GIN` index and `pgvector` `HNSW` index on `chunks`.
2. **Multi-Format Parser:** Built `document_parser_service.py` supporting PDF (`pypdf`), DOCX (`python-docx`), XLSX (`openpyxl`), CSV, HTML (`beautifulsoup4`), Markdown, and TXT.
3. **Token-Aware Chunker:** Built `chunking_service.py` using `tiktoken` sliding windows with overlap while preserving line and page provenance.
4. **Gemini Embedder & Streaming LLM:** Built `embedding_service.py` (768-dim batch & query embeddings) and `llm_service.py` (async token streaming).
5. **Async Celery Ingestion:** Wired `POST /api/v1/documents/upload` -> MinIO storage -> Celery `process_document` worker -> parse, chunk, embed, and persist `Chunk` rows.
6. **Hybrid Retrieval & SSE Chat:** Implemented `hybrid_search` (pgvector cosine + PostgreSQL FTS fused via Reciprocal Rank Fusion) and `POST /api/v1/chat` SSE streaming with persisted `ChatSession`, `Message`, and `Citation` records.
7. **Polished RAG UI:** Built `ProjectRagWorkspace` with source upload + live status polling, hybrid search explorer, and streaming Gemini chat with expandable citation chips.

---

## 4. Resulting End-to-End Flow
```text
Upload (Next.js) ─> FastAPI ─> MinIO ─> Celery Worker (Parse -> Chunk -> Gemini Embed) ─> Postgres + pgvector
Question (Next.js) ─> FastAPI SSE ─> Hybrid Search (HNSW + GIN + RRF) ─> Gemini Stream ─> Cited Answer
```

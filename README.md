# ATLAS — AI-Powered Developer Knowledge & Code Intelligence Platform

Atlas is a multi-tenant developer knowledge & code intelligence platform featuring hybrid search (PostgreSQL + `pgvector` + full-text RRF), AST-aware code indexing, and a multi-step tool-calling AI agent powered by **Google Gemini**.

---

## Development Setup (Hybrid: Docker Infra + Local App Servers)

1. **Create `.env` from template:**
   ```powershell
   Copy-Item .env.example .env
   ```
   Fill in `GOOGLE_API_KEY` and a strong `SECRET_KEY`.

2. **Start infrastructure services (`db`, `redis`, `minio`):**
   ```powershell
   docker compose up -d
   ```

3. **Run Backend API locally (fast hot-reload):**
   ```powershell
   cd backend
   ..\.venv\Scripts\alembic.exe upgrade head
   ..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
   ```
   Swagger UI: `http://localhost:8000/docs`

4. **Run Celery Worker locally (Phase 1+):**
   ```powershell
   cd backend
   ..\.venv\Scripts\celery.exe -A app.core.celery_app.celery_app worker --loglevel=info --pool=solo
   ```

5. **Run Frontend locally:**
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
   Frontend UI: `http://localhost:3000`
   MinIO Console: `http://localhost:9001` (`minioadmin` / `minioadmin`)

---

## Full-Stack Docker Mode

To build and run the entire stack inside containers:
```powershell
docker compose --profile full up --build
```

---

## Running Tests

```powershell
cd backend
..\.venv\Scripts\pytest.exe -v
```

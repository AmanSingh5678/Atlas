# Atlas — Project Context & Structure Reference

> Captured on: 2026-12-05

## 1. Overview
**Atlas** (`D:\atlas`) is an early-stage Python AI/RAG backend project intended to build a multi-format **data ingestion and semantic chunking pipeline** using **FastAPI**, **LangChain**, **Google Gemini**, and **PostgreSQL with `pgvector`**.

At the time of capture, the workspace is at initial setup: the virtual environment is populated, the target ingestion architecture is sketched in `atlas.excalidraw`, and implementation in `backend/app.py` has just begun.

---

## 2. Repository & Environment Metadata
- **Workspace Path:** `D:\atlas`
- **Git Branch:** `main` (tracks `origin/main`)
- **Git Remote (`origin`):** `https://github.com/AmanSingh5678/Atlas`
- **Latest Commit:** `3fe4c6b` (`3fe4c6b4d5d2bc6ad81472ffb5a5435e3835ed73`) — `"Initial setup"` by Aman Singh (`Tue Oct 6 13:01:06 2026 +0530`), adding `.gitignore`
- **Untracked Working Tree Items:** `backend/` (note: `atlas.excalidraw`, `requirements.txt`, and `.venv/` are ignored by `.gitignore`)
- **Python Environment (`.venv/`):**
  - Python `3.12.8` (`C:\Users\singh\AppData\Local\Programs\Python\Python312\python.exe`)
  - `include-system-site-packages = false`
  - 78 installed packages

---

## 3. Directory Structure
```text
D:\atlas
├── .git/               # Git repository metadata (main -> origin/main)
├── .venv/              # Python 3.12.8 virtual environment (ignored)
├── backend/            # Backend source directory (untracked)
│   └── app.py          # Incomplete Python stub
├── .gitignore          # Git ignore configuration (tracked)
├── atlas.excalidraw    # Pipeline architecture diagram (ignored)
├── model.md            # This project context reference file
└── requirements.txt    # Pip dependency list (ignored by *.txt rule)
```

---

## 4. File-by-File Breakdown

### `.gitignore` (Plain text, 7 lines, 60 bytes, tracked)
```gitignore
*.excalidraw
*.txt
.venv/
venv
__pycache__/
*.pyc
.env
```
- **Note:** The `*.txt` rule matches `requirements.txt`, so `requirements.txt` is currently ignored by Git.

### `requirements.txt` (Plain text, 11 lines, 168 bytes, ignored via `*.txt`)
```text
langchain
langchain-community
langchain-google-genai
langchain-text-splitters
pypdf
python-dotenv
psycopg[binary]
pgvector
langchain-postgres
fastapi 
uvicorn
```

### `backend/app.py` (Python source, 1 line, 9 bytes, untracked)
- Current content is an incomplete stub:
```python
import la
```

### `atlas.excalidraw` (Excalidraw v2 JSON, 1,253 lines, 30,640 bytes, ignored via `*.excalidraw`)
- **Source tool:** VS Code Excalidraw extension (`pomdtr.excalidraw-editor`)
- **Active elements:** 30 total (`0` deleted)
  - `10` rectangles
  - `9` text elements
  - `11` arrows
- **Diagram labels & pipeline flow:**
  - Title / container: `data ingetion pipeline`
  - Source node: `data`
  - Format nodes (top to bottom): `excel`, `pdf`, `doc`, `txt`, `html`, `md`
  - Target node: `semantic / chunker`

---

## 5. Installed `.venv` Key Packages (78 total)
Notable packages installed in `D:\atlas\.venv`:
- **Web / API:** `fastapi 0.142.2`, `uvicorn 0.54.0`, `starlette 1.7.0`, `pydantic 2.13.5`, `pydantic-settings 2.15.0`
- **LangChain / LangGraph:** `langchain-classic 1.0.8`, `langchain-community 0.4.2`, `langchain-core 1.6.6`, `langchain-google-genai 4.4.0`, `langchain-postgres 0.0.18`, `langchain-protocol 0.0.19`, `langchain-text-splitters 1.1.3`, `langgraph 1.2.13`, `langsmith 0.14.4`
- **Google GenAI:** `google-genai 2.28.0`, `google-auth 2.60.0`
- **Database / Vector Store:** `pgvector 0.3.6`, `psycopg 3.3.6`, `psycopg-binary 3.3.6`, `psycopg-pool 3.3.3`, `asyncpg 0.31.0`, `SQLAlchemy 2.1.3`
- **Document & Config Utilities:** `pypdf 6.19.0`, `python-dotenv 1.2.4`, `PyYAML 6.0.3`, `numpy 2.5.3`, `httpx 0.28.1`

---

## 6. Notable Observations for Future Work
1. `requirements.txt` is currently excluded from Git because `.gitignore` has `*.txt`. Add `!requirements.txt` if it should be version-controlled.
2. `backend/app.py` is currently an unfinished stub (`import la`).
3. `atlas.excalidraw` outlines ingestion support for `excel`, `pdf`, `doc`, `txt`, `html`, and `md` into a `semantic / chunker`, whereas `requirements.txt` currently only includes `pypdf` for document parsing (additional loaders/parsers for Excel, Word `.doc`/`.docx`, and HTML may be needed depending on LangChain loader usage).

import io
import uuid

import docx
from httpx import AsyncClient
import openpyxl
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chunk import Chunk
from app.models.document import Document
from app.models.source import IndexStatus, Source
from app.services.chunking_service import chunk_prose, chunk_sections
from app.services.document_parser_service import parse_document_bytes
from app.services.retrieval_service import reciprocal_rank_fusion


def test_parse_document_formats() -> None:
    # Markdown / TXT
    md_sections = parse_document_bytes(b"# Atlas\nLine 2", filename="guide.md")
    assert len(md_sections) == 1
    assert "Atlas" in md_sections[0].text

    # HTML strips scripts
    html = b"<html><head><script>alert(1)</script></head><body><h1>Docs</h1><p>Hello</p></body></html>"
    html_sections = parse_document_bytes(html, filename="index.html")
    assert len(html_sections) == 1
    assert "Docs" in html_sections[0].text
    assert "alert" not in html_sections[0].text

    # CSV
    csv_sections = parse_document_bytes(b"name,role\nAlice,owner\n", filename="team.csv")
    assert len(csv_sections) == 1
    assert "Alice | owner" in csv_sections[0].text

    # DOCX
    doc_buf = io.BytesIO()
    d = docx.Document()
    d.add_paragraph("Atlas architecture overview")
    d.save(doc_buf)
    docx_sections = parse_document_bytes(doc_buf.getvalue(), filename="arch.docx")
    assert len(docx_sections) == 1
    assert "Atlas architecture overview" in docx_sections[0].text

    # XLSX
    xl_buf = io.BytesIO()
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Endpoints"
    ws.append(["Path", "Method"])
    ws.append(["/health", "GET"])
    wb.save(xl_buf)
    xlsx_sections = parse_document_bytes(xl_buf.getvalue(), filename="routes.xlsx")
    assert len(xlsx_sections) == 1
    assert "Sheet: Endpoints" in xlsx_sections[0].text
    assert "/health | GET" in xlsx_sections[0].text


def test_chunk_prose_line_and_page_provenance() -> None:
    text = "\n".join(f"Line {i}: Atlas retrieval pipeline documentation entry." for i in range(1, 25))
    chunks = chunk_prose(text, chunk_size=40, chunk_overlap=10, page_number=3)
    assert len(chunks) >= 2
    assert chunks[0].start_line == 1
    assert chunks[0].page_number == 3
    assert chunks[0].token_count > 0
    assert chunks[-1].end_line == 24


def test_reciprocal_rank_fusion() -> None:
    a, b, c = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    fused = reciprocal_rank_fusion([[a, b, c], [b, a]])
    assert fused[0][0] in {a, b}
    assert fused[-1][0] == c


class _InMemoryStorage:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    def upload_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        self.objects[key] = data
        return key

    def download_bytes(self, key: str) -> bytes:
        return self.objects[key]

    def delete_object(self, key: str) -> None:
        self.objects.pop(key, None)


@pytest.mark.asyncio
async def test_upload_search_and_sse_chat_flow(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_storage = _InMemoryStorage()
    dispatched_doc_ids: list[str] = []

    monkeypatch.setattr("app.api.v1.endpoints.documents.get_storage_service", lambda: fake_storage)
    monkeypatch.setattr(
        "app.api.v1.endpoints.documents.process_document.delay",
        lambda doc_id: dispatched_doc_ids.append(doc_id),
    )

    async def fake_embed_query(query: str) -> list[float]:
        return [1.0, 0.0, 0.0, 0.0]

    async def fake_stream_completion(messages, *, system_prompt=None, temperature=0.2):
        yield {"type": "token", "text": "Atlas uses "}
        yield {"type": "token", "text": "pgvector hybrid search [1]."}
        yield {"type": "usage", "total_tokens": 42}

    monkeypatch.setattr("app.services.retrieval_service.embed_query", fake_embed_query)
    monkeypatch.setattr("app.api.v1.endpoints.chat.stream_completion", fake_stream_completion)

    # Register & create workspace + project
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "rag@example.com",
            "password": "StrongPassword123!",
            "full_name": "RAG Builder",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["tokens"]["access_token"]
    org_id = reg.json()["default_organization_id"]
    headers = {"Authorization": f"Bearer {token}"}

    ws = await client.post(
        "/api/v1/workspaces",
        json={"organization_id": org_id, "name": "RAG WS"},
        headers=headers,
    )
    proj = await client.post(
        "/api/v1/projects",
        json={"workspace_id": ws.json()["id"], "name": "RAG Project"},
        headers=headers,
    )
    project_id = proj.json()["id"]

    # Upload a markdown document
    upload_res = await client.post(
        "/api/v1/documents/upload",
        data={"project_id": project_id},
        files={"file": ("architecture.md", b"# Atlas\nAtlas uses pgvector hybrid search and RRF.", "text/markdown")},
        headers=headers,
    )
    assert upload_res.status_code == 201
    source_id = upload_res.json()["id"]
    assert len(dispatched_doc_ids) == 1

    # Simulate worker ingestion synchronously in the test session
    doc_uuid = uuid.UUID(dispatched_doc_ids[0])
    doc = await db_session.get(Document, doc_uuid)
    assert doc is not None and doc.storage_key is not None
    sections = parse_document_bytes(fake_storage.download_bytes(doc.storage_key), filename=doc.filename)
    chunks = chunk_sections(sections)
    for idx, ch in enumerate(chunks):
        db_session.add(
            Chunk(
                document_id=doc.id,
                chunk_index=idx,
                content=ch.content,
                token_count=ch.token_count,
                start_line=ch.start_line,
                end_line=ch.end_line,
                page_number=ch.page_number,
                embedding=[1.0, 0.0, 0.0, 0.0],
            )
        )
    source = await db_session.get(Source, uuid.UUID(source_id))
    assert source is not None
    source.status = IndexStatus.READY
    await db_session.commit()

    # List sources shows READY + chunk_count
    sources_res = await client.get(f"/api/v1/documents/sources?project_id={project_id}", headers=headers)
    assert sources_res.status_code == 200
    assert sources_res.json()[0]["status"] == "ready"
    assert sources_res.json()[0]["chunk_count"] >= 1

    # Hybrid search returns the uploaded chunk
    search_res = await client.post(
        "/api/v1/search",
        json={"project_id": project_id, "query": "pgvector hybrid search", "top_k": 5},
        headers=headers,
    )
    assert search_res.status_code == 200
    hits = search_res.json()["results"]
    assert len(hits) == 1
    assert hits[0]["filename"] == "architecture.md"

    # SSE chat streams session, citations, tokens, and done
    chat_res = await client.post(
        "/api/v1/chat",
        json={"project_id": project_id, "query": "How does Atlas search?"},
        headers=headers,
    )
    assert chat_res.status_code == 200
    body = chat_res.text
    assert "event: session" in body
    assert "event: citations" in body
    assert "event: token" in body
    assert "event: done" in body
    assert "pgvector hybrid search [1]." in body

    # Sessions & messages persisted
    sessions_res = await client.get(f"/api/v1/chat/sessions?project_id={project_id}", headers=headers)
    assert sessions_res.status_code == 200
    session_id = sessions_res.json()[0]["id"]

    msgs_res = await client.get(f"/api/v1/chat/sessions/{session_id}/messages", headers=headers)
    assert msgs_res.status_code == 200
    msgs = msgs_res.json()
    assert len(msgs) == 2
    assert msgs[1]["role"] == "assistant"
    assert len(msgs[1]["citations"]) == 1

    # Delete source cleans up storage and chunks
    del_res = await client.delete(f"/api/v1/documents/sources/{source_id}", headers=headers)
    assert del_res.status_code == 204
    remaining_chunks = (await db_session.scalars(select(Chunk))).all()
    assert remaining_chunks == []

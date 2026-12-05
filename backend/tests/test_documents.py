from httpx import AsyncClient
import pytest


@pytest.mark.asyncio
async def test_documents_endpoints_return_501_in_phase_0(client: AsyncClient) -> None:
    res = await client.post("/api/v1/documents/upload")
    assert res.status_code == 501


@pytest.mark.skip(reason="Pending Phase 1 document ingestion pipeline")
@pytest.mark.asyncio
async def test_document_upload_and_chunking(client: AsyncClient) -> None:
    pass

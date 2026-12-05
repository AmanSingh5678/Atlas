import hashlib
from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_project_with_role
from app.core.database import get_db
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.source import IndexStatus, Source, SourceType
from app.models.user import Role, User
from app.schemas.document import DocumentRead, SourceWithDocumentsRead
from app.services.document_parser_service import SUPPORTED_EXTENSIONS
from app.services.storage_service import get_storage_service
from app.workers.tasks_documents import process_document

router = APIRouter()


async def _build_source_read(db: AsyncSession, source: Source) -> SourceWithDocumentsRead:
    docs = list(
        (
            await db.scalars(
                select(Document)
                .where(Document.source_id == source.id)
                .order_by(Document.created_at.asc())
            )
        ).all()
    )
    chunk_count = int(
        await db.scalar(
            select(func.count(Chunk.id))
            .join(Document, Chunk.document_id == Document.id)
            .where(Document.source_id == source.id)
        )
        or 0
    )
    return SourceWithDocumentsRead(
        id=source.id,
        project_id=source.project_id,
        name=source.name,
        source_type=source.source_type,
        status=source.status,
        error_message=source.error_message,
        metadata_json=source.metadata_json,
        created_at=source.created_at,
        documents=[DocumentRead.model_validate(d) for d in docs],
        chunk_count=chunk_count,
    )


@router.post("/upload", response_model=SourceWithDocumentsRead, status_code=status.HTTP_201_CREATED)
async def upload_document(
    project_id: uuid.UUID = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SourceWithDocumentsRead:
    await get_project_with_role(
        db,
        project_id=project_id,
        user_id=current_user.id,
        min_role=Role.MEMBER,
    )

    filename = Path(file.filename or "upload.txt").name
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    content_hash = hashlib.sha256(raw_bytes).hexdigest()
    mime_type = file.content_type or "application/octet-stream"

    source = Source(
        project_id=project_id,
        name=filename,
        source_type=SourceType.DOCUMENT,
        status=IndexStatus.PENDING,
        metadata_json={"extension": ext, "uploaded_by": str(current_user.id)},
    )
    db.add(source)
    await db.flush()

    doc_id = uuid.uuid4()
    storage_key = f"projects/{project_id}/{doc_id}/{filename}"
    get_storage_service().upload_bytes(storage_key, raw_bytes, content_type=mime_type)

    document = Document(
        id=doc_id,
        source_id=source.id,
        filename=filename,
        mime_type=mime_type,
        file_size=len(raw_bytes),
        storage_key=storage_key,
        content_hash=content_hash,
    )
    db.add(document)
    await db.commit()
    await db.refresh(source)

    process_document.delay(str(document.id))
    return await _build_source_read(db, source)


@router.get("/sources", response_model=list[SourceWithDocumentsRead])
async def list_sources(
    project_id: uuid.UUID = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[SourceWithDocumentsRead]:
    await get_project_with_role(
        db,
        project_id=project_id,
        user_id=current_user.id,
        min_role=Role.VIEWER,
    )
    sources = (
        await db.scalars(
            select(Source)
            .where(Source.project_id == project_id)
            .order_by(Source.created_at.desc())
        )
    ).all()
    return [await _build_source_read(db, s) for s in sources]


@router.get("/sources/{source_id}", response_model=SourceWithDocumentsRead)
async def get_source(
    source_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SourceWithDocumentsRead:
    source = await db.get(Source, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found.")
    await get_project_with_role(
        db,
        project_id=source.project_id,
        user_id=current_user.id,
        min_role=Role.VIEWER,
    )
    return await _build_source_read(db, source)


@router.post("/sources/{source_id}/reprocess", response_model=SourceWithDocumentsRead)
async def reprocess_source(
    source_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SourceWithDocumentsRead:
    source = await db.get(Source, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found.")
    await get_project_with_role(
        db,
        project_id=source.project_id,
        user_id=current_user.id,
        min_role=Role.MEMBER,
    )
    docs = (
        await db.scalars(select(Document).where(Document.source_id == source.id))
    ).all()
    if not docs:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Source has no documents.")

    source.status = IndexStatus.PENDING
    source.error_message = None
    await db.commit()
    await db.refresh(source)

    for doc in docs:
        process_document.delay(str(doc.id))
    return await _build_source_read(db, source)


@router.delete("/sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_source(
    source_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    source = await db.get(Source, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found.")
    await get_project_with_role(
        db,
        project_id=source.project_id,
        user_id=current_user.id,
        min_role=Role.MEMBER,
    )

    docs = (
        await db.scalars(select(Document).where(Document.source_id == source.id))
    ).all()
    storage = get_storage_service()
    for doc in docs:
        if doc.storage_key:
            try:
                storage.delete_object(doc.storage_key)
            except Exception:
                pass

    await db.delete(source)
    await db.commit()

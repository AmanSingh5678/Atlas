import json
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_project_with_role
from app.core.database import get_db
from app.models.chat import ChatSession, Citation, Message, MessageRole
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.user import Role, User
from app.schemas.chat import ChatRequest, ChatSessionRead, CitationRead, MessageRead
from app.services.chunking_service import count_tokens
from app.services.llm_service import stream_completion
from app.services.retrieval_service import RetrievedChunk, hybrid_search

router = APIRouter()

_RAG_SYSTEM_PROMPT = """You are Atlas, an accurate developer documentation assistant.
Answer the user's question using the provided numbered context excerpts.
Rules:
1. Cite supporting excerpts inline using [1], [2], etc. matching the context numbers.
2. Be concise, technical, and precise.
3. If the provided context does not contain enough information to answer, clearly state what is missing rather than guessing."""


def _format_sse(event: str, data: dict[str, object]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


def _build_context_block(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "No indexed project documents matched the query."
    sections: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        loc_parts: list[str] = []
        if chunk.page_number is not None:
            loc_parts.append(f"p.{chunk.page_number}")
        if chunk.start_line is not None and chunk.end_line is not None:
            loc_parts.append(f"L{chunk.start_line}-{chunk.end_line}")
        loc = f" ({', '.join(loc_parts)})" if loc_parts else ""
        sections.append(f"[{idx}] {chunk.filename}{loc}:\n{chunk.content}")
    return "\n\n---\n\n".join(sections)


@router.post("")
async def chat_stream(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    await get_project_with_role(
        db,
        project_id=payload.project_id,
        user_id=current_user.id,
        min_role=Role.VIEWER,
    )

    if payload.session_id is not None:
        session = await db.get(ChatSession, payload.session_id)
        if (
            session is None
            or session.project_id != payload.project_id
            or session.user_id != current_user.id
        ):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
    else:
        title = payload.query.strip()[:60] or "New Chat"
        session = ChatSession(
            project_id=payload.project_id,
            user_id=current_user.id,
            title=title,
        )
        db.add(session)
        await db.flush()

    history_rows = list(
        (
            await db.scalars(
                select(Message)
                .where(Message.session_id == session.id)
                .order_by(Message.created_at.desc())
                .limit(8)
            )
        ).all()
    )
    history_rows.reverse()

    user_message = Message(
        session_id=session.id,
        role=MessageRole.USER,
        content=payload.query.strip(),
        token_count=count_tokens(payload.query),
    )
    db.add(user_message)
    await db.commit()
    await db.refresh(session)

    async def event_generator():
        start_time = time.perf_counter()
        yield _format_sse("session", {"session_id": str(session.id), "title": session.title})

        try:
            retrieved = await hybrid_search(
                db,
                project_id=payload.project_id,
                query=payload.query,
                top_k=6,
            )

            citation_payload = [
                {
                    "index": idx,
                    "chunk_id": str(c.chunk_id),
                    "filename": c.filename,
                    "page_number": c.page_number,
                    "start_line": c.start_line,
                    "end_line": c.end_line,
                    "relevance_score": c.score,
                    "excerpt": c.content[:260],
                }
                for idx, c in enumerate(retrieved, start=1)
            ]
            yield _format_sse("citations", {"citations": citation_payload})

            context_block = _build_context_block(retrieved)
            llm_messages = [
                {"role": m.role.value, "content": m.content}
                for m in history_rows
                if m.role in (MessageRole.USER, MessageRole.ASSISTANT)
            ]
            llm_messages.append(
                {
                    "role": "user",
                    "content": f"Project Context:\n{context_block}\n\nQuestion:\n{payload.query.strip()}",
                }
            )

            answer_parts: list[str] = []
            total_tokens = 0
            async for event in stream_completion(
                llm_messages,
                system_prompt=_RAG_SYSTEM_PROMPT,
            ):
                if event.get("type") == "token":
                    text_piece = str(event["text"])
                    answer_parts.append(text_piece)
                    yield _format_sse("token", {"text": text_piece})
                elif event.get("type") == "usage":
                    total_tokens = int(event.get("total_tokens", 0))

            full_answer = "".join(answer_parts).strip()
            latency_ms = int((time.perf_counter() - start_time) * 1000)

            assistant_message = Message(
                session_id=session.id,
                role=MessageRole.ASSISTANT,
                content=full_answer,
                token_count=total_tokens or count_tokens(full_answer),
                latency_ms=latency_ms,
            )
            db.add(assistant_message)
            await db.flush()

            for chunk in retrieved:
                db.add(
                    Citation(
                        message_id=assistant_message.id,
                        chunk_id=chunk.chunk_id,
                        relevance_score=chunk.score,
                    )
                )
            await db.commit()

            yield _format_sse(
                "done",
                {
                    "session_id": str(session.id),
                    "message_id": str(assistant_message.id),
                    "token_count": assistant_message.token_count,
                    "latency_ms": latency_ms,
                },
            )
        except Exception as exc:
            await db.rollback()
            yield _format_sse("error", {"detail": str(exc)})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/sessions", response_model=list[ChatSessionRead])
async def list_sessions(
    project_id: uuid.UUID = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ChatSessionRead]:
    await get_project_with_role(
        db,
        project_id=project_id,
        user_id=current_user.id,
        min_role=Role.VIEWER,
    )
    sessions = (
        await db.scalars(
            select(ChatSession)
            .where(
                ChatSession.project_id == project_id,
                ChatSession.user_id == current_user.id,
            )
            .order_by(ChatSession.updated_at.desc())
        )
    ).all()
    return list(sessions)


@router.get("/sessions/{session_id}/messages", response_model=list[MessageRead])
async def list_session_messages(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[MessageRead]:
    session = await db.get(ChatSession, session_id)
    if session is None or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
    await get_project_with_role(
        db,
        project_id=session.project_id,
        user_id=current_user.id,
        min_role=Role.VIEWER,
    )

    messages = list(
        (
            await db.scalars(
                select(Message)
                .where(Message.session_id == session.id)
                .order_by(Message.created_at.asc())
            )
        ).all()
    )
    if not messages:
        return []

    msg_ids = [m.id for m in messages]
    cit_rows = (
        await db.execute(
            select(Citation, Chunk, Document)
            .join(Chunk, Citation.chunk_id == Chunk.id)
            .join(Document, Chunk.document_id == Document.id)
            .where(Citation.message_id.in_(msg_ids))
            .order_by(Citation.relevance_score.desc())
        )
    ).all()

    citations_by_msg: dict[uuid.UUID, list[CitationRead]] = {}
    for citation, chunk, doc in cit_rows:
        citations_by_msg.setdefault(citation.message_id, []).append(
            CitationRead(
                id=citation.id,
                chunk_id=citation.chunk_id,
                relevance_score=citation.relevance_score,
                filename=doc.filename,
                start_line=chunk.start_line,
                end_line=chunk.end_line,
                page_number=chunk.page_number,
                excerpt=chunk.content[:260],
            )
        )

    return [
        MessageRead(
            id=m.id,
            session_id=m.session_id,
            role=m.role,
            content=m.content,
            token_count=m.token_count,
            latency_ms=m.latency_ms,
            created_at=m.created_at,
            citations=citations_by_msg.get(m.id, []),
        )
        for m in messages
    ]


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    session = await db.get(ChatSession, session_id)
    if session is None or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
    await db.delete(session)
    await db.commit()

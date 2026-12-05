from collections.abc import AsyncIterator
from typing import Any, Optional

from google.genai import types

from app.core.config import settings
from app.services.embedding_service import get_gemini_client


def _to_gemini_contents(messages: list[dict[str, Any]]) -> list[types.Content]:
    contents: list[types.Content] = []
    for msg in messages:
        role = "model" if msg.get("role") == "assistant" else "user"
        text = str(msg.get("content", ""))
        contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=text)],
            )
        )
    return contents


async def stream_completion(
    messages: list[dict[str, Any]],
    *,
    system_prompt: Optional[str] = None,
    temperature: float = 0.2,
) -> AsyncIterator[dict[str, Any]]:
    """
    Stream chat completion tokens from Google Gemini (`settings.LLM_MODEL`).
    Yields dicts: `{"type": "token", "text": "..."}` and final `{"type": "usage", "total_tokens": N}`.
    """
    client = get_gemini_client()
    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        temperature=temperature,
    )
    contents = _to_gemini_contents(messages)
    total_tokens = 0

    stream = await client.aio.models.generate_content_stream(
        model=settings.LLM_MODEL,
        contents=contents,
        config=config,
    )
    async for chunk in stream:
        if chunk.text:
            yield {"type": "token", "text": chunk.text}
        if chunk.usage_metadata and chunk.usage_metadata.total_token_count:
            total_tokens = int(chunk.usage_metadata.total_token_count)

    yield {"type": "usage", "total_tokens": total_tokens}

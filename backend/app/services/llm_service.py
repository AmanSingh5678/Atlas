from collections.abc import AsyncIterator
from typing import Any, Optional

from google import genai
from google.genai import types

from app.core.config import settings


def _get_gemini_client() -> genai.Client:
    api_key = (settings.GOOGLE_API_KEY or "").strip()
    if not api_key or api_key == "your-google-gemini-api-key":
        raise RuntimeError(
            "GOOGLE_API_KEY is not configured. Add a valid Gemini API key in .env."
        )
    return genai.Client(api_key=api_key)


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
    client = _get_gemini_client()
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

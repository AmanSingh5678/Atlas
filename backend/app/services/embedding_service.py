from typing import Sequence

from google import genai
from google.genai import types

from app.core.config import Settings, settings

_PLACEHOLDER_KEY = "your-google-gemini-api-key"


def get_gemini_client() -> genai.Client:
    """Create a Gemini SDK client, refreshing settings from .env if needed."""
    api_key = (settings.GOOGLE_API_KEY or "").strip()
    if not api_key or api_key == _PLACEHOLDER_KEY:
        fresh = Settings()
        api_key = (fresh.GOOGLE_API_KEY or "").strip()
        if api_key and api_key != _PLACEHOLDER_KEY:
            settings.GOOGLE_API_KEY = api_key

    if not api_key or api_key == _PLACEHOLDER_KEY:
        raise RuntimeError(
            "GOOGLE_API_KEY is not configured. Add a valid Gemini API key in .env."
        )
    return genai.Client(api_key=api_key)


def embed_texts_sync(
    texts: Sequence[str],
    *,
    batch_size: int = 50,
) -> list[list[float]]:
    """Synchronously embed document chunks using Google Gemini (used by Celery workers)."""
    items = [t for t in texts]
    if not items:
        return []

    client = get_gemini_client()
    vectors: list[list[float]] = []

    for start in range(0, len(items), batch_size):
        batch = items[start : start + batch_size]
        response = client.models.embed_content(
            model=settings.EMBEDDING_MODEL,
            contents=batch,
            config=types.EmbedContentConfig(
                output_dimensionality=settings.EMBEDDING_DIM,
                task_type="RETRIEVAL_DOCUMENT",
            ),
        )
        if not response.embeddings or len(response.embeddings) != len(batch):
            raise RuntimeError("Gemini embedding API returned an unexpected embedding count.")
        for emb in response.embeddings:
            vectors.append(list(emb.values or []))

    return vectors


async def embed_texts(
    texts: Sequence[str],
    *,
    batch_size: int = 50,
) -> list[list[float]]:
    """Asynchronously embed document chunks using Google Gemini."""
    items = [t for t in texts]
    if not items:
        return []

    client = get_gemini_client()
    vectors: list[list[float]] = []

    for start in range(0, len(items), batch_size):
        batch = items[start : start + batch_size]
        response = await client.aio.models.embed_content(
            model=settings.EMBEDDING_MODEL,
            contents=batch,
            config=types.EmbedContentConfig(
                output_dimensionality=settings.EMBEDDING_DIM,
                task_type="RETRIEVAL_DOCUMENT",
            ),
        )
        if not response.embeddings or len(response.embeddings) != len(batch):
            raise RuntimeError("Gemini embedding API returned an unexpected embedding count.")
        for emb in response.embeddings:
            vectors.append(list(emb.values or []))

    return vectors


async def embed_query(query: str) -> list[float]:
    """Asynchronously embed a single search query using Google Gemini."""
    client = get_gemini_client()
    response = await client.aio.models.embed_content(
        model=settings.EMBEDDING_MODEL,
        contents=query,
        config=types.EmbedContentConfig(
            output_dimensionality=settings.EMBEDDING_DIM,
            task_type="RETRIEVAL_QUERY",
        ),
    )
    if not response.embeddings or not response.embeddings[0].values:
        raise RuntimeError("Gemini embedding API did not return a query vector.")
    return list(response.embeddings[0].values)

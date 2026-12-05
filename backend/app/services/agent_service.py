from collections.abc import AsyncIterator
from typing import Any
import uuid

TOOL_SPECS: list[dict[str, Any]] = [
    {"name": "search_docs", "description": "Hybrid search across uploaded project documentation."},
    {"name": "search_code", "description": "Hybrid search across indexed repository source files."},
    {"name": "get_symbol", "description": "Fetch exact definition and signature for a symbol."},
    {"name": "get_relationships", "description": "Traverse callers, callees, and imports in the code graph."},
    {"name": "read_file", "description": "Read a line range from an indexed file."},
]


async def run_agent(
    *,
    project_id: uuid.UUID,
    message_id: uuid.UUID,
    goal: str,
    max_steps: int = 6,
) -> AsyncIterator[dict[str, Any]]:
    """Phase 3: Multi-step tool-calling agent loop."""
    raise NotImplementedError("run_agent will be implemented in Phase 3.")
    yield {}  # pragma: no cover

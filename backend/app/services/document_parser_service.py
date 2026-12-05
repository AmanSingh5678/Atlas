import csv
from dataclasses import dataclass
import io
from pathlib import Path
from typing import Any, Optional

from bs4 import BeautifulSoup
import docx
import openpyxl
from pypdf import PdfReader


@dataclass
class ParsedSection:
    text: str
    page_number: Optional[int] = None
    metadata: Optional[dict[str, Any]] = None


SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".md",
    ".markdown",
    ".txt",
    ".log",
    ".rst",
    ".html",
    ".htm",
    ".docx",
    ".doc",
    ".xlsx",
    ".xlsm",
    ".csv",
    ".json",
    ".yaml",
    ".yml",
}


def _decode_bytes(data: bytes) -> str:
    for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def parse_document_bytes(
    data: bytes,
    *,
    filename: str,
    mime_type: Optional[str] = None,
) -> list[ParsedSection]:
    """Extract readable text sections (with page/sheet provenance) from uploaded bytes."""
    ext = Path(filename).suffix.lower()

    if ext == ".pdf" or mime_type == "application/pdf":
        reader = PdfReader(io.BytesIO(data))
        sections: list[ParsedSection] = []
        for idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                sections.append(ParsedSection(text=text, page_number=idx))
        return sections

    if ext == ".docx" or (
        mime_type
        == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ):
        document = docx.Document(io.BytesIO(data))
        parts: list[str] = []
        for para in document.paragraphs:
            if para.text.strip():
                parts.append(para.text)
        for table in document.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        joined = "\n".join(parts).strip()
        return [ParsedSection(text=joined)] if joined else []

    if ext == ".doc":
        # Legacy binary .doc is not natively supported by python-docx; try readable text fallback
        raw_text = "".join(ch for ch in _decode_bytes(data) if ch.isprintable() or ch in "\n\r\t").strip()
        if not raw_text:
            raise ValueError("Legacy binary .doc files are unsupported; please convert to .docx or .pdf.")
        return [ParsedSection(text=raw_text)]

    if ext in {".xlsx", ".xlsm"} or (
        mime_type
        == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    ):
        wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)
        sections = []
        try:
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                rows_text: list[str] = []
                for row in ws.iter_rows(values_only=True):
                    cells = [str(cell).strip() if cell is not None else "" for cell in row]
                    if any(cells):
                        rows_text.append(" | ".join(cells))
                if rows_text:
                    sections.append(
                        ParsedSection(
                            text=f"# Sheet: {sheet_name}\n" + "\n".join(rows_text),
                            metadata={"sheet": sheet_name},
                        )
                    )
        finally:
            wb.close()
        return sections

    if ext == ".csv" or mime_type == "text/csv":
        decoded = _decode_bytes(data)
        reader = csv.reader(io.StringIO(decoded))
        rows = [" | ".join(col.strip() for col in row) for row in reader if any(col.strip() for col in row)]
        joined = "\n".join(rows).strip()
        return [ParsedSection(text=joined)] if joined else []

    if ext in {".html", ".htm"} or mime_type == "text/html":
        soup = BeautifulSoup(_decode_bytes(data), "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        lines = [line.strip() for line in soup.get_text("\n").splitlines() if line.strip()]
        joined = "\n".join(lines).strip()
        return [ParsedSection(text=joined)] if joined else []

    # Default text-based formats (.md, .txt, .json, .yaml, .rst, .log, etc.)
    text = _decode_bytes(data).strip()
    return [ParsedSection(text=text)] if text else []

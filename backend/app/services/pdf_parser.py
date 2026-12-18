import io
from typing import List, Optional, Tuple
from pypdf import PdfReader

MAX_PDF_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB


class PdfValidationError(Exception):
    """Raised when an uploaded file fails PDF validation."""


def validate_pdf_bytes(filename: str, content_type: Optional[str], data: bytes) -> None:
    if not filename.lower().endswith(".pdf"):
        raise PdfValidationError("Only .pdf files are supported.")
    if content_type and "pdf" not in content_type.lower() and content_type != "application/octet-stream":
        raise PdfValidationError(f"Unsupported content type: {content_type}")
    if not data or len(data) < 8:
        raise PdfValidationError("Uploaded PDF file is empty.")
    if len(data) > MAX_PDF_SIZE_BYTES:
        raise PdfValidationError("PDF exceeds the 15 MB upload limit.")
    if not data[:8].lstrip().startswith(b"%PDF-"):
        raise PdfValidationError("Invalid PDF signature. File must be a valid PDF document.")


def extract_pages_from_pdf(data: bytes) -> List[Tuple[int, str]]:
    """Extract text per 1-indexed page from PDF bytes."""
    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception as exc:
        raise PdfValidationError(f"Could not parse PDF document: {exc}") from exc

    pages: List[Tuple[int, str]] = []
    for idx, page in enumerate(reader.pages, start=1):
        try:
            text = (page.extract_text() or "").strip()
        except Exception:
            text = ""
        pages.append((idx, text))
    return pages

import pymupdf

from app.core.config import Settings
from app.core.errors import AgentError
from app.utils.text_cleaner import clean_pdf_text


def validate_pdf(data: bytes, settings: Settings) -> None:
    if len(data) > settings.max_pdf_bytes:
        raise AgentError("The PDF exceeds the configured upload size limit.", 413)
    if not data.startswith(b"%PDF-"):
        raise AgentError("Upload a valid PDF document.", 415)


def extract_text(data: bytes, settings: Settings) -> str:
    """Extract bounded text from an unencrypted, text-based PDF."""
    try:
        with pymupdf.open(stream=data, filetype="pdf") as document:
            if document.needs_pass:
                raise AgentError("Password-protected PDFs are unsupported.")
            if document.page_count > settings.max_pdf_pages:
                raise AgentError("The PDF exceeds the configured page limit.", 413)
            pages = []
            length = 0
            for page in document:
                text = clean_pdf_text(page.get_text(sort=True))
                length += len(text) + 1
                if length > settings.max_resume_chars:
                    raise AgentError("The PDF exceeds the configured text limit.", 413)
                pages.append(text)
    except (pymupdf.FileDataError, RuntimeError, ValueError) as exc:
        raise AgentError("The PDF could not be read.") from exc
    text = "\n".join(pages).strip()
    if not text:
        raise AgentError("The PDF has no extractable text. Upload a text-based resume.")
    return text

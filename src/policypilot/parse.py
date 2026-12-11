"""Text extraction. markitdown handles docx/pdf/html/xlsx/pptx; .eml uses the
stdlib email parser (more reliable for raw message files). Scanned (image-only)
PDFs - which markitdown returns empty for - fall back to OCR (PyMuPDF + RapidOCR).
"""
from __future__ import annotations

from email import policy
from email.parser import BytesParser
from pathlib import Path

_md = None
_ocr = None


def _get_md():
    global _md
    if _md is None:
        from markitdown import MarkItDown

        _md = MarkItDown()
    return _md


def _get_ocr():
    global _ocr
    if _ocr is None:
        from rapidocr_onnxruntime import RapidOCR

        _ocr = RapidOCR()
    return _ocr


def extract_text(path: Path) -> str:
    """Return the plain/Markdown text of a document."""
    if path.suffix.lower() == ".eml":
        return _extract_eml(path)
    result = _get_md().convert(str(path))
    text = (getattr(result, "text_content", None) or getattr(result, "markdown", "") or "").strip()
    if not text and path.suffix.lower() == ".pdf":
        text = _ocr_pdf(path)  # scanned PDF with no text layer
    return text


def _ocr_pdf(path: Path) -> str:
    import io

    import numpy as np
    import pymupdf
    from PIL import Image

    ocr = _get_ocr()
    pages: list[str] = []
    with pymupdf.open(path) as doc:
        for page in doc:
            pix = page.get_pixmap(dpi=200)
            img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
            result, _ = ocr(np.array(img))
            if result:
                pages.append("\n".join(line[1] for line in result))
    return "\n\n".join(pages).strip()


def _extract_eml(path: Path) -> str:
    with open(path, "rb") as f:
        msg = BytesParser(policy=policy.default).parse(f)
    parts: list[str] = []
    for header in ("From", "To", "Cc", "Date", "Subject"):
        value = msg.get(header)
        if value:
            parts.append(f"{header}: {value}")
    body = msg.get_body(preferencelist=("plain", "html"))
    if body is not None:
        parts.append("")
        parts.append(body.get_content().strip())
    return "\n".join(parts).strip()

"""Document text and metadata extraction for TXT, PDF, scanned PDF, and image files."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

import fitz

from app.services.ocr.ocr_service import OCRError, extract_text_from_image_bytes, extract_text_from_image_file

MAX_SCANNED_PDF_OCR_PAGES = 25
MIN_EMBEDDED_PDF_CHARS = 20


class ExtractionError(RuntimeError):
    """Raised when an evidence document cannot be parsed or extracted."""


@dataclass
class ExtractionResult:
    """Structured result returned by all document extractors."""

    extracted_text: str
    extraction_method: str
    metadata: Dict[str, Any] = field(default_factory=dict)


def extract_txt_file(file_path: Path) -> ExtractionResult:
    """Decode plain text evidence using safe encoding fallbacks."""
    raw = file_path.read_bytes()
    if b"\x00" in raw:
        raise ExtractionError("Text file contains binary NUL bytes.")

    decoded_text = None
    used_encoding = "utf-8"
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            decoded_text = raw.decode(encoding)
            used_encoding = encoding
            break
        except UnicodeDecodeError:
            continue

    if decoded_text is None:
        raise ExtractionError("Unable to decode text file with supported encodings.")

    cleaned = decoded_text.strip()
    lines = cleaned.splitlines()
    return ExtractionResult(
        extracted_text=cleaned,
        extraction_method="text_reader",
        metadata={
            "encoding": used_encoding,
            "line_count": len(lines),
            "char_count": len(cleaned),
        },
    )


def extract_pdf_file(file_path: Path) -> ExtractionResult:
    """Extract embedded text from PDF via PyMuPDF, falling back to OCR on scanned pages."""
    try:
        doc = fitz.open(str(file_path))
    except Exception as exc:
        raise ExtractionError(f"Corrupted or unreadable PDF ({exc.__class__.__name__}).") from exc

    try:
        if doc.is_encrypted:
            raise ExtractionError("PDF is password-protected or encrypted and cannot be extracted.")

        page_count = doc.page_count
        raw_meta = doc.metadata or {}
        pdf_meta: Dict[str, Any] = {
            "page_count": page_count,
            "pdf_title": raw_meta.get("title") or None,
            "pdf_author": raw_meta.get("author") or None,
            "pdf_creation_date": raw_meta.get("creationDate") or None,
        }

        page_texts: List[str] = []
        for page in doc:
            page_texts.append(page.get_text("text").strip())

        combined_embedded = "\n\n".join(t for t in page_texts if t).strip()
        if len(combined_embedded) >= MIN_EMBEDDED_PDF_CHARS:
            pdf_meta["ocr_used"] = False
            pdf_meta["char_count"] = len(combined_embedded)
            return ExtractionResult(
                extracted_text=combined_embedded,
                extraction_method="pymupdf",
                metadata=pdf_meta,
            )

        # Fallback to OCR for scanned PDFs with little or no embedded text
        ocr_pages: List[str] = []
        pages_to_scan = min(page_count, MAX_SCANNED_PDF_OCR_PAGES)
        for index in range(pages_to_scan):
            pix = doc[index].get_pixmap(dpi=180)
            png_bytes = pix.tobytes("png")
            page_ocr_text, _ = extract_text_from_image_bytes(png_bytes)
            if page_ocr_text:
                ocr_pages.append(f"[Page {index + 1}]\n{page_ocr_text}")

        combined_ocr = "\n\n".join(ocr_pages).strip()
        pdf_meta["ocr_used"] = True
        pdf_meta["ocr_pages_scanned"] = pages_to_scan
        pdf_meta["char_count"] = len(combined_ocr)

        return ExtractionResult(
            extracted_text=combined_ocr or combined_embedded,
            extraction_method="pymupdf+tesseract_ocr",
            metadata=pdf_meta,
        )
    except OCRError as exc:
        raise ExtractionError(str(exc)) from exc
    except ExtractionError:
        raise
    except Exception as exc:
        raise ExtractionError(f"PDF extraction failed ({exc.__class__.__name__}).") from exc
    finally:
        doc.close()


def extract_evidence_file(file_path: Path, file_type: str) -> ExtractionResult:
    """Dispatch extraction by validated evidence file type."""
    if not file_path.exists():
        raise ExtractionError("Stored evidence file could not be located on disk.")

    normalized_type = file_type.lower()
    if normalized_type == "txt":
        return extract_txt_file(file_path)
    if normalized_type == "pdf":
        return extract_pdf_file(file_path)
    if normalized_type in {"jpg", "jpeg", "png"}:
        try:
            text, img_meta = extract_text_from_image_file(file_path)
        except OCRError as exc:
            raise ExtractionError(str(exc)) from exc
        img_meta["char_count"] = len(text)
        return ExtractionResult(
            extracted_text=text,
            extraction_method="tesseract_ocr",
            metadata=img_meta,
        )

    raise ExtractionError(f"Unsupported evidence type '{file_type}'.")

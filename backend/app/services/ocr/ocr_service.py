"""OCR service powered by Tesseract (pytesseract) and Pillow."""

from io import BytesIO
from pathlib import Path
import shutil
from typing import Any, Dict, Optional, Tuple

from PIL import Image, ImageOps, UnidentifiedImageError
import pytesseract
from pytesseract import TesseractNotFoundError

from app.core.config import get_settings


class OCRError(RuntimeError):
    """Raised when image decoding or Tesseract OCR fails."""


def resolve_tesseract_cmd() -> Optional[str]:
    """Locate the Tesseract executable from config, PATH, or standard Windows install paths."""
    configured = get_settings().TESSERACT_CMD.strip()
    if configured:
        return configured if Path(configured).exists() else None

    in_path = shutil.which("tesseract")
    if in_path:
        return in_path

    candidates = [
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
        Path.home() / "AppData" / "Local" / "Programs" / "Tesseract-OCR" / "tesseract.exe",
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return None


def _run_tesseract(image: Image.Image) -> str:
    """Configure pytesseract executable and extract text from a Pillow image."""
    tesseract_cmd = resolve_tesseract_cmd()
    if not tesseract_cmd:
        raise OCRError(
            "Tesseract OCR executable not found. Install Tesseract OCR or set TESSERACT_CMD."
        )
    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    try:
        normalized = ImageOps.exif_transpose(image)
        if normalized.mode not in ("RGB", "L"):
            normalized = normalized.convert("RGB")
        # Upscale small images so Tesseract achieves higher character accuracy
        if normalized.width < 1200 and normalized.height < 800:
            scale = 2
            normalized = normalized.resize(
                (normalized.width * scale, normalized.height * scale),
                Image.Resampling.LANCZOS,
            )
        text = pytesseract.image_to_string(normalized)
        return text.strip()
    except TesseractNotFoundError as exc:
        raise OCRError("Tesseract OCR executable could not be launched.") from exc
    except Exception as exc:
        raise OCRError(f"OCR processing failed ({exc.__class__.__name__}).") from exc


def extract_text_from_image_bytes(image_bytes: bytes) -> Tuple[str, Dict[str, Any]]:
    """Run OCR on raw image bytes (used for scanned PDF page rendering)."""
    try:
        with Image.open(BytesIO(image_bytes)) as img:
            img.load()
            meta = {
                "width": img.width,
                "height": img.height,
                "image_format": img.format or "PNG",
            }
            text = _run_tesseract(img)
            return text, meta
    except OCRError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise OCRError(f"Image data could not be decoded ({exc.__class__.__name__}).") from exc


def extract_text_from_image_file(file_path: Path) -> Tuple[str, Dict[str, Any]]:
    """Run OCR on an image file stored in private evidence storage."""
    try:
        with Image.open(file_path) as img:
            img.load()
            meta = {
                "width": img.width,
                "height": img.height,
                "image_format": img.format or file_path.suffix.lstrip(".").upper(),
            }
            text = _run_tesseract(img)
            return text, meta
    except OCRError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise OCRError(f"Corrupted or unreadable image file ({exc.__class__.__name__}).") from exc

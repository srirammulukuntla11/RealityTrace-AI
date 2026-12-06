"""File upload security: extension, MIME, magic-byte checks, safe naming, and private storage."""

import hashlib
from pathlib import Path
import re
from typing import Dict, Set, Tuple
import uuid

from fastapi import UploadFile

from app.core.config import get_settings

ALLOWED_EXTENSIONS: Set[str] = {"pdf", "txt", "jpg", "jpeg", "png"}

ALLOWED_MIME_TYPES: Dict[str, Set[str]] = {
    "pdf": {"application/pdf", "application/x-pdf", "application/octet-stream"},
    "txt": {"text/plain", "text/csv", "application/octet-stream"},
    "jpg": {"image/jpeg", "image/pjpeg", "application/octet-stream"},
    "jpeg": {"image/jpeg", "image/pjpeg", "application/octet-stream"},
    "png": {"image/png", "application/octet-stream"},
}

CANONICAL_MIME_TYPES: Dict[str, str] = {
    "pdf": "application/pdf",
    "txt": "text/plain",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
}

CHUNK_SIZE = 65536


class FileValidationError(ValueError):
    """Raised when an uploaded file fails security or format validation."""


def sanitize_display_filename(filename: str | None) -> str:
    """Strip path components and unsafe control characters for safe display storage."""
    raw_name = Path(filename or "evidence").name
    cleaned = re.sub(r"[\x00-\x1f\x7f]+", "_", raw_name).strip()
    return cleaned[:200] or "evidence"


def extract_safe_extension(filename: str | None) -> str:
    """Extract and validate a lowercased file extension against the allowlist."""
    if not filename or "." not in filename:
        raise FileValidationError("File must have an extension (.pdf, .txt, .jpg, .jpeg, .png).")
    ext = Path(filename).suffix.lstrip(".").lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise FileValidationError(
            f"Unsupported file extension '.{ext}'. Allowed: pdf, txt, jpg, jpeg, png."
        )
    return ext


def validate_magic_bytes(header: bytes, extension: str) -> None:
    """Verify actual file signature matches the declared extension."""
    if len(header) == 0:
        raise FileValidationError("Uploaded file is empty (0 bytes).")

    if extension == "pdf":
        if not header.startswith(b"%PDF-"):
            raise FileValidationError("File content does not match a valid PDF header.")
        return

    if extension == "png":
        if not header.startswith(b"\x89PNG\r\n\x1a\n"):
            raise FileValidationError("File content does not match a valid PNG signature.")
        return

    if extension in {"jpg", "jpeg"}:
        if not header.startswith(b"\xff\xd8\xff"):
            raise FileValidationError("File content does not match a valid JPEG signature.")
        return

    if extension == "txt":
        if b"\x00" in header:
            raise FileValidationError("Text file contains binary NUL bytes and was rejected.")
        try:
            header.decode("utf-8")
        except UnicodeDecodeError:
            try:
                header.decode("latin-1")
            except UnicodeDecodeError as exc:
                raise FileValidationError("Text file could not be decoded safely.") from exc


def resolve_private_file_path(investigation_id: str, stored_filename: str) -> Path:
    """Resolve an evidence path strictly inside the configured private upload directory."""
    if not re.fullmatch(r"[a-fA-F0-9]{24}", investigation_id):
        raise FileValidationError("Invalid investigation ID for storage path.")
    if not re.fullmatch(r"[a-f0-9]{32}\.(pdf|txt|jpg|jpeg|png)", stored_filename):
        raise FileValidationError("Invalid stored filename format.")

    upload_root = get_settings().upload_path.resolve()
    target = (upload_root / investigation_id / stored_filename).resolve()
    if not target.is_relative_to(upload_root):
        raise FileValidationError("Path traversal attempt detected.")
    return target


async def validate_and_store_upload(
    upload: UploadFile,
    investigation_id: str,
) -> Tuple[str, str, str, int, str]:
    """
    Validate extension, MIME type, magic bytes, and size limit, then stream to private storage.

    Returns:
        (safe_original_filename, stored_filename, canonical_mime, file_size, sha256_hex)
    """
    settings = get_settings()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    original_filename = sanitize_display_filename(upload.filename)
    extension = extract_safe_extension(original_filename)

    declared_mime = (upload.content_type or "application/octet-stream").split(";")[0].strip().lower()
    if declared_mime and declared_mime not in ALLOWED_MIME_TYPES[extension]:
        raise FileValidationError(
            f"MIME type '{declared_mime}' is not allowed for '.{extension}' files."
        )

    stored_filename = f"{uuid.uuid4().hex}.{extension}"
    target_path = resolve_private_file_path(investigation_id, stored_filename)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    hasher = hashlib.sha256()
    total_size = 0
    first_chunk = b""

    try:
        with target_path.open("wb") as out_file:
            while True:
                chunk = await upload.read(CHUNK_SIZE)
                if not chunk:
                    break
                if total_size == 0:
                    first_chunk = chunk[:4096]
                total_size += len(chunk)
                if total_size > max_bytes:
                    raise FileValidationError(
                        f"File '{original_filename}' exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB."
                    )
                if extension == "txt" and b"\x00" in chunk:
                    raise FileValidationError("Text file contains binary NUL bytes and was rejected.")
                hasher.update(chunk)
                out_file.write(chunk)

        if total_size == 0:
            raise FileValidationError("Uploaded file is empty (0 bytes).")

        validate_magic_bytes(first_chunk, extension)
    except Exception:
        if target_path.exists():
            target_path.unlink(missing_ok=True)
        raise
    finally:
        await upload.close()

    return (
        original_filename,
        stored_filename,
        CANONICAL_MIME_TYPES[extension],
        total_size,
        hasher.hexdigest(),
    )

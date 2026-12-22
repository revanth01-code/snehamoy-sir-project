"""Safe multipart attachment validation, storage, and TTL cleanup service."""

from __future__ import annotations

import hashlib
import io
import json
import re
import time
import uuid
import zipfile
from datetime import UTC, datetime
from pathlib import Path

from fastapi import UploadFile

from app.config import Settings
from app.schemas.attachments import AttachmentUploadItem

_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
_PDF_PAGE_RE = re.compile(rb"/Type\s*/Page(?![A-Za-z])")

_IMAGE_EXTENSIONS: dict[str, set[str]] = {
    ".jpg": {"image/jpeg", "image/jpg"},
    ".jpeg": {"image/jpeg", "image/jpg"},
    ".png": {"image/png"},
    ".webp": {"image/webp"},
}

_DOC_EXTENSIONS: dict[str, set[str]] = {
    ".pdf": {"application/pdf"},
    ".txt": {"text/plain"},
    ".md": {"text/markdown", "text/plain", "text/x-markdown"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/octet-stream",
    },
}

_MIME_BY_EXT: dict[str, str] = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


class AttachmentValidationError(ValueError):
    """Raised when an uploaded file fails extension, MIME, size, or content checks."""


def sanitize_filename(raw_name: str | None) -> tuple[str, str]:
    """Return (sanitized_filename, lowercase_extension) and reject path traversal."""
    if not raw_name or not raw_name.strip():
        raise AttachmentValidationError("Uploaded file has an empty filename.")
    if "\x00" in raw_name:
        raise AttachmentValidationError("Filename contains null bytes.")

    # Reject explicit traversal segments before taking basename
    if ".." in raw_name.replace("\\", "/").split("/"):
        raise AttachmentValidationError("Unsafe path traversal sequence in filename.")

    base = Path(raw_name.replace("\\", "/")).name
    if not base or base in {".", ".."}:
        raise AttachmentValidationError("Invalid filename.")

    ext = Path(base).suffix.lower()
    stem = Path(base).stem
    safe_stem = _SAFE_NAME_RE.sub("_", stem).strip("._") or "attachment"
    safe_stem = safe_stem[:80]
    return f"{safe_stem}{ext}", ext


def _validate_image_bytes(ext: str, data: bytes) -> None:
    if len(data) < 12:
        raise AttachmentValidationError("Image file is empty or truncated.")
    if ext in {".jpg", ".jpeg"} and not data.startswith(b"\xff\xd8\xff"):
        raise AttachmentValidationError("File content does not match JPEG magic bytes.")
    if ext == ".png" and not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise AttachmentValidationError("File content does not match PNG magic bytes.")
    if ext == ".webp" and not (data.startswith(b"RIFF") and data[8:12] == b"WEBP"):
        raise AttachmentValidationError("File content does not match WebP magic bytes.")


def _validate_pdf_bytes(data: bytes, max_pages: int) -> tuple[int | None, list[str]]:
    header = data[:1024].lstrip()
    if not header.startswith(b"%PDF-"):
        raise AttachmentValidationError("File content does not match PDF header (%PDF-).")
    if b"%%EOF" not in data[-2048:] and b"endobj" not in data:
        raise AttachmentValidationError("PDF appears truncated or corrupted.")
    if b"/JavaScript" in data or b"/JS " in data or b"/Launch" in data:
        raise AttachmentValidationError("PDF contains active JavaScript or launch actions, which are disallowed.")

    pages = len(_PDF_PAGE_RE.findall(data))
    warnings: list[str] = []
    if pages > max_pages:
        raise AttachmentValidationError(
            f"PDF page count ({pages}) exceeds maximum allowed ({max_pages})."
        )
    if pages == 0:
        warnings.append("PDF page count could not be determined from uncompressed page markers.")
        return None, warnings
    return pages, warnings


def _validate_text_bytes(data: bytes) -> None:
    if b"\x00" in data:
        raise AttachmentValidationError("Text/Markdown file contains binary null bytes.")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AttachmentValidationError("Text/Markdown file must be valid UTF-8.") from exc


def _validate_docx_bytes(data: bytes, max_uncompressed_bytes: int) -> list[str]:
    if not data.startswith(b"PK\x03\x04"):
        raise AttachmentValidationError("DOCX file is not a valid ZIP/OOXML container.")
    try:
        with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
            names = zf.namelist()
            if "word/document.xml" not in names:
                raise AttachmentValidationError("DOCX archive is missing 'word/document.xml'.")
            for info in zf.infolist():
                lower_name = info.filename.lower()
                if "vbaproject.bin" in lower_name or lower_name.endswith(".bin"):
                    raise AttachmentValidationError("DOCX contains embedded binary/macro content, which is disallowed.")
                if ".." in info.filename.split("/"):
                    raise AttachmentValidationError("DOCX archive contains unsafe entry paths.")
            total_uncompressed = sum(info.file_size for info in zf.infolist())
            if total_uncompressed > max_uncompressed_bytes:
                raise AttachmentValidationError(
                    f"DOCX uncompressed size ({total_uncompressed} bytes) exceeds limit ({max_uncompressed_bytes} bytes)."
                )
            if len(data) > 0 and (total_uncompressed / len(data)) > 100:
                raise AttachmentValidationError("DOCX compression ratio exceeds safety threshold.")
    except zipfile.BadZipFile as exc:
        raise AttachmentValidationError("Corrupted DOCX archive.") from exc
    return []


def cleanup_expired_attachments(storage_dir: Path, ttl_seconds: int) -> int:
    """Remove attachment files and metadata older than ttl_seconds."""
    if not storage_dir.exists():
        return 0
    now = time.time()
    removed = 0
    for meta_path in storage_dir.glob("*.meta.json"):
        try:
            age = now - meta_path.stat().st_mtime
            if age > ttl_seconds:
                attachment_id = meta_path.name.removesuffix(".meta.json")
                _delete_attachment_files(storage_dir, attachment_id)
                removed += 1
        except OSError:
            continue
    return removed


def _delete_attachment_files(storage_dir: Path, attachment_id: str) -> bool:
    deleted = False
    for path in storage_dir.glob(f"{attachment_id}*"):
        try:
            if path.is_file():
                path.unlink()
                deleted = True
        except OSError:
            continue
    return deleted


async def store_validated_attachment(
    upload: UploadFile,
    settings: Settings,
) -> AttachmentUploadItem:
    """Validate an uploaded file (extension, MIME, size, magic bytes) and store safely."""
    storage_dir = settings.attachment_storage_dir.resolve()
    storage_dir.mkdir(parents=True, exist_ok=True)
    cleanup_expired_attachments(storage_dir, settings.attachment_ttl_seconds)

    sanitized_name, ext = sanitize_filename(upload.filename)
    if ext in _IMAGE_EXTENSIONS:
        kind = "image"
        allowed_mimes = _IMAGE_EXTENSIONS[ext]
    elif ext in _DOC_EXTENSIONS:
        kind = "document"
        allowed_mimes = _DOC_EXTENSIONS[ext]
    else:
        raise AttachmentValidationError(
            f"Unsupported file extension '{ext or '(none)'}'. Supported: JPG, JPEG, PNG, WebP, PDF, TXT, MD, DOCX."
        )

    content_type = (upload.content_type or "").split(";")[0].strip().lower()
    if content_type and content_type not in allowed_mimes:
        raise AttachmentValidationError(
            f"MIME type '{content_type}' does not match extension '{ext}'."
        )

    # Read up to max_file_size_bytes + 1 to enforce size limit without unbounded memory use
    max_bytes = settings.attachment_max_file_size_bytes
    data = await upload.read(max_bytes + 1)
    if len(data) == 0:
        raise AttachmentValidationError("Uploaded file is empty.")
    if len(data) > max_bytes:
        raise AttachmentValidationError(
            f"File size exceeds maximum allowed limit ({max_bytes} bytes)."
        )

    page_count: int | None = None
    warnings: list[str] = []

    if kind == "image":
        _validate_image_bytes(ext, data)
    elif ext == ".pdf":
        page_count, warnings = _validate_pdf_bytes(data, settings.attachment_max_pdf_pages)
    elif ext in {".txt", ".md"}:
        _validate_text_bytes(data)
    elif ext == ".docx":
        warnings = _validate_docx_bytes(data, settings.attachment_max_docx_uncompressed_bytes)

    attachment_id = uuid.uuid4().hex
    payload_path = storage_dir / f"{attachment_id}{ext}"
    meta_path = storage_dir / f"{attachment_id}.meta.json"

    # Ensure resolved paths remain strictly inside storage_dir
    if payload_path.resolve().parent != storage_dir or meta_path.resolve().parent != storage_dir:
        raise AttachmentValidationError("Resolved attachment path escaped storage root.")

    payload_path.write_bytes(data)
    sha256 = hashlib.sha256(data).hexdigest()
    item = AttachmentUploadItem(
        attachment_id=attachment_id,
        original_filename=Path((upload.filename or "").replace("\\", "/")).name or sanitized_name,
        sanitized_filename=sanitized_name,
        extension=ext,
        mime_type=_MIME_BY_EXT[ext],
        size_bytes=len(data),
        sha256=sha256,
        kind=kind,
        status="uploaded",
        created_at=datetime.now(UTC).isoformat(),
        page_count=page_count,
        warnings=warnings,
    )
    meta_path.write_text(item.model_dump_json(indent=2), encoding="utf-8")
    return item


def load_attachment_metadata(attachment_id: str, settings: Settings) -> tuple[AttachmentUploadItem, Path] | None:
    """Load validated attachment metadata and payload path if present and not expired."""
    if not re.fullmatch(r"[a-f0-9]{32}", attachment_id):
        return None
    storage_dir = settings.attachment_storage_dir.resolve()
    cleanup_expired_attachments(storage_dir, settings.attachment_ttl_seconds)
    meta_path = storage_dir / f"{attachment_id}.meta.json"
    if not meta_path.exists():
        return None
    raw = json.loads(meta_path.read_text(encoding="utf-8"))
    item = AttachmentUploadItem.model_validate(raw)
    payload_path = storage_dir / f"{attachment_id}{item.extension}"
    if not payload_path.exists():
        return None
    return item, payload_path


def delete_attachment(attachment_id: str, settings: Settings) -> bool:
    """Delete an attachment and its metadata by ID."""
    if not re.fullmatch(r"[a-f0-9]{32}", attachment_id):
        return False
    storage_dir = settings.attachment_storage_dir.resolve()
    return _delete_attachment_files(storage_dir, attachment_id)

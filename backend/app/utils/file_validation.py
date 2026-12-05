from __future__ import annotations

import hashlib
import io
import os
import re
import zipfile
from dataclasses import dataclass

from pypdf import PdfReader

from app.core.errors import PayloadTooLargeError, UnsupportedMediaTypeError, ValidationError

ALLOWED_MIME_TYPES = {
    "pdf": {"application/pdf", "application/x-pdf"},
    "docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/zip",
        "application/octet-stream",
    },
}

MAX_DOCX_UNCOMPRESSED_BYTES = 25 * 1024 * 1024  # 25 MB zip-bomb guard
MAX_DOCX_ENTRIES = 500


@dataclass
class ValidatedFile:
    ext: str
    mime_type: str
    sha256: str
    size_bytes: int
    safe_filename: str


def sanitize_filename(filename: str) -> str:
    base = os.path.basename(filename or "resume")
    cleaned = re.sub(r"[^A-Za-z0-9._ -]", "_", base).strip()
    return (cleaned[:120] or "resume")


def validate_resume_upload(
    data: bytes,
    filename: str,
    content_type: str,
    *,
    max_upload_mb: int = 5,
    max_pdf_pages: int = 10,
) -> ValidatedFile:
    if not data:
        raise ValidationError("Uploaded file is empty", code="FILE_INVALID")

    size_bytes = len(data)
    max_bytes = max_upload_mb * 1024 * 1024
    if size_bytes > max_bytes:
        raise PayloadTooLargeError(
            f"File exceeds {max_upload_mb} MB limit",
            details={"max_mb": max_upload_mb, "size_bytes": size_bytes},
        )

    safe_name = sanitize_filename(filename)
    ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
    if ext not in {"pdf", "docx"}:
        raise UnsupportedMediaTypeError(
            "Only PDF and DOCX files are supported",
            details={"extension": ext},
        )

    mime = (content_type or "").split(";")[0].strip().lower()
    if mime and mime not in ALLOWED_MIME_TYPES[ext]:
        raise UnsupportedMediaTypeError(
            f"Unsupported MIME type '{mime}' for .{ext}",
            details={"mime_type": mime},
        )

    if ext == "pdf":
        _validate_pdf_bytes(data, max_pdf_pages=max_pdf_pages)
        canonical_mime = "application/pdf"
    else:
        _validate_docx_bytes(data)
        canonical_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    digest = hashlib.sha256(data).hexdigest()
    return ValidatedFile(
        ext=ext,
        mime_type=canonical_mime,
        sha256=digest,
        size_bytes=size_bytes,
        safe_filename=safe_name,
    )


def _validate_pdf_bytes(data: bytes, *, max_pdf_pages: int) -> None:
    if not data.startswith(b"%PDF-"):
        raise ValidationError("File content does not match PDF signature", code="FILE_INVALID")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ValidationError("Encrypted PDFs are not supported", code="FILE_INVALID")
        num_pages = len(reader.pages)
        if num_pages == 0:
            raise ValidationError("PDF contains zero pages", code="FILE_INVALID")
        if num_pages > max_pdf_pages:
            raise ValidationError(
                f"PDF exceeds maximum of {max_pdf_pages} pages",
                code="FILE_INVALID",
                details={"pages": num_pages, "max_pages": max_pdf_pages},
            )
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError("Corrupted or unreadable PDF file", code="FILE_INVALID") from exc


def _validate_docx_bytes(data: bytes) -> None:
    if not data.startswith(b"PK\x03\x04"):
        raise ValidationError("File content does not match DOCX signature", code="FILE_INVALID")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            infos = zf.infolist()
            if len(infos) > MAX_DOCX_ENTRIES:
                raise ValidationError("DOCX archive has too many entries", code="FILE_INVALID")
            total_uncompressed = 0
            names = set()
            for info in infos:
                if ".." in info.filename or info.filename.startswith("/"):
                    raise ValidationError("Unsafe path inside DOCX archive", code="FILE_INVALID")
                total_uncompressed += max(0, info.file_size)
                if total_uncompressed > MAX_DOCX_UNCOMPRESSED_BYTES:
                    raise ValidationError("DOCX uncompressed content exceeds safety limit", code="FILE_INVALID")
                names.add(info.filename)
            if "word/document.xml" not in names:
                raise ValidationError("File is a ZIP archive but not a valid DOCX document", code="FILE_INVALID")
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError("Corrupted or unreadable DOCX file", code="FILE_INVALID") from exc

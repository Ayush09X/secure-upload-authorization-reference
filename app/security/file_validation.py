"""Safe local file-upload validation and storage helpers."""
from __future__ import annotations

import os
import secrets
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.config import settings

ALLOWED_EXTENSIONS = {".txt", ".pdf", ".png", ".jpg", ".jpeg"}
ALLOWED_CONTENT_TYPES = {
    ".txt": {"text/plain", "application/octet-stream"},
    ".pdf": {"application/pdf", "application/octet-stream"},
    ".png": {"image/png", "application/octet-stream"},
    ".jpg": {"image/jpeg", "application/octet-stream"},
    ".jpeg": {"image/jpeg", "application/octet-stream"},
}


def extension_for(filename: str) -> str:
    return Path(filename or "").suffix.lower()


def validate_extension(filename: str) -> str:
    extension = extension_for(filename)
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid file type")
    return extension


def validate_content_type(extension: str, content_type: str | None) -> None:
    if content_type and content_type not in ALLOWED_CONTENT_TYPES[extension]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid file type")


def safe_stored_filename(extension: str) -> str:
    return f"{secrets.token_hex(16)}{extension}"


async def save_upload(file: UploadFile) -> tuple[str, int]:
    """Stream an authorized upload to disk with a hard size limit."""
    extension = validate_extension(file.filename or "")
    validate_content_type(extension, file.content_type)

    upload_dir = Path(settings.upload_dir).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = safe_stored_filename(extension)
    destination = (upload_dir / stored_filename).resolve()

    if destination.parent != upload_dir:
        raise HTTPException(status_code=400, detail="Invalid upload path")

    total = 0
    try:
        with destination.open("xb") as output:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > settings.max_upload_bytes:
                    raise HTTPException(status_code=413, detail="File too large")
                output.write(chunk)
    except HTTPException:
        destination.unlink(missing_ok=True)
        raise
    except OSError:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="Unable to store file")
    finally:
        await file.close()

    return stored_filename, total

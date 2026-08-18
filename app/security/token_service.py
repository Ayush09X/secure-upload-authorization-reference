"""Opaque upload-token generation, hashing, validation, expiration, and revocation."""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import UploadToken

PURPOSE = "file_upload"
TOKEN_BYTES = 32


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def generate_token() -> str:
    """Return a 256-bit cryptographically random URL-safe token."""
    return secrets.token_urlsafe(TOKEN_BYTES)


def hash_token(token: str) -> str:
    """Hash a high-entropy bearer token for database storage."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_upload_token(
    db: Session, ticket_id: int, expires_in_seconds: int | None = None
) -> tuple[str, UploadToken]:
    """Create a ticket-bound upload token and persist only its hash."""
    token = generate_token()
    now = utcnow()
    expires_at = (
        now + timedelta(seconds=expires_in_seconds)
        if expires_in_seconds is not None
        else None
    )
    record = UploadToken(
        ticket_id=ticket_id,
        token_hash=hash_token(token),
        purpose=PURPOSE,
        created_at=now,
        expires_at=expires_at,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return token, record


def verify_token(db: Session, ticket_id: int, token: str) -> UploadToken | None:
    """Return a valid token record or None without disclosing failure reasons."""
    if not token:
        return None

    token_hash = hash_token(token)
    record = db.scalar(
        select(UploadToken).where(
            UploadToken.ticket_id == ticket_id,
            UploadToken.token_hash == token_hash,
            UploadToken.purpose == PURPOSE,
        )
    )
    if record is None:
        return None

    now = utcnow()
    if record.revoked_at is not None:
        return None
    if record.expires_at is not None:
        expires_at = record.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= now:
            return None

    record.last_used_at = now
    db.commit()
    return record


def revoke_upload_token(db: Session, token: str) -> UploadToken | None:
    """Revoke a token by its plaintext value, if it exists."""
    if not token:
        return None
    record = db.scalar(
        select(UploadToken).where(
            UploadToken.token_hash == hash_token(token),
            UploadToken.purpose == PURPOSE,
        )
    )
    if record is None:
        return None
    if record.revoked_at is None:
        record.revoked_at = utcnow()
        db.commit()
        db.refresh(record)
    return record

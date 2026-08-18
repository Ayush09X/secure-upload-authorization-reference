"""Server-side authorization gate for ticket-specific uploads."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.security.token_service import verify_token


def authorize_upload(db: Session, ticket_id: int, token: str) -> bool:
    """Authorize an upload only with a valid token bound to the requested ticket."""
    return verify_token(db, ticket_id, token) is not None

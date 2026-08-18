"""Optional stateless HMAC token implementation for comparison purposes."""
from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timezone

from app.config import settings

PURPOSE = "file_upload"


def _secret() -> bytes:
    if not settings.hmac_secret_key:
        raise RuntimeError("HMAC_SECRET_KEY is required for the HMAC implementation")
    return settings.hmac_secret_key.encode("utf-8")


def create_hmac_token(ticket_id: int, expires_at: datetime | None = None) -> str:
    payload = {
        "ticket_id": ticket_id,
        "purpose": PURPOSE,
        "exp": int(expires_at.timestamp()) if expires_at else None,
        "nonce": secrets.token_urlsafe(16),
    }
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    signature = hmac.new(_secret(), raw, hashlib.sha256).digest()
    return ".".join(
        [
            base64.urlsafe_b64encode(raw).decode().rstrip("="),
            base64.urlsafe_b64encode(signature).decode().rstrip("="),
        ]
    )


def verify_hmac_token(token: str, ticket_id: int) -> bool:
    try:
        encoded_payload, encoded_signature = token.split(".", 1)
        raw = base64.urlsafe_b64decode(encoded_payload + "===")
        supplied_signature = base64.urlsafe_b64decode(encoded_signature + "===")
        expected_signature = hmac.new(_secret(), raw, hashlib.sha256).digest()
        if not hmac.compare_digest(supplied_signature, expected_signature):
            return False
        payload = json.loads(raw.decode("utf-8"))
        if payload.get("purpose") != PURPOSE:
            return False
        if int(payload.get("ticket_id")) != ticket_id:
            return False
        exp = payload.get("exp")
        if exp is not None and int(exp) <= int(datetime.now(timezone.utc).timestamp()):
            return False
        return True
    except (ValueError, TypeError, KeyError, json.JSONDecodeError, UnicodeDecodeError, binascii.Error):
        return False

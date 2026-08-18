"""Token service tests (secure implementation)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import UploadToken
from app.security import token_service


def test_token_generation_returns_string():
    token = token_service.generate_token()
    assert isinstance(token, str)
    assert token


def test_token_randomness():
    tokens = {token_service.generate_token() for _ in range(200)}
    assert len(tokens) == 200


def test_token_length():
    # 32 bytes urlsafe-base64 encoded -> 43 characters.
    assert len(token_service.generate_token()) == 43


def test_plaintext_token_is_never_stored(db, ticket):
    plaintext, record = token_service.create_upload_token(db, ticket["id"])
    assert record.token_hash != plaintext
    assert plaintext not in record.token_hash
    all_hashes = [r.token_hash for r in db.scalars(select(UploadToken)).all()]
    assert plaintext not in all_hashes


def test_token_hash_verification(db, ticket):
    plaintext, _ = token_service.create_upload_token(db, ticket["id"])
    assert token_service.verify_token(db, ticket["id"], plaintext) is not None
    assert token_service.verify_token(db, ticket["id"], "wrong-token") is None


def test_token_belongs_to_correct_ticket(db, ticket):
    plaintext, record = token_service.create_upload_token(db, ticket["id"])
    assert record.ticket_id == ticket["id"]
    verified = token_service.verify_token(db, ticket["id"], plaintext)
    assert verified is not None
    assert verified.ticket_id == ticket["id"]


def test_token_cannot_authorize_another_ticket(db, client, ticket):
    other = client.post("/tickets", json={"email": "other@example.com"}).json()
    plaintext, _ = token_service.create_upload_token(db, ticket["id"])
    assert token_service.verify_token(db, other["id"], plaintext) is None


def test_token_revocation(db, ticket):
    plaintext, _ = token_service.create_upload_token(db, ticket["id"])
    record = token_service.revoke_upload_token(db, plaintext)
    assert record is not None
    assert record.revoked_at is not None
    assert token_service.verify_token(db, ticket["id"], plaintext) is None


def test_token_expiration(db, ticket):
    plaintext, record = token_service.create_upload_token(db, ticket["id"], 60)
    assert record.expires_at is not None

    # Force the token into the past to simulate expiry.
    record.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
    assert token_service.verify_token(db, ticket["id"], plaintext) is None


def test_future_expiring_token_is_valid(db, ticket):
    plaintext, record = token_service.create_upload_token(db, ticket["id"], 3600)
    assert record.expires_at is not None
    assert token_service.verify_token(db, ticket["id"], plaintext) is not None


def test_non_expiring_token_when_omitted(db, ticket):
    _, record = token_service.create_upload_token(db, ticket["id"], None)
    assert record.expires_at is None


def test_last_used_at_updates_on_successful_use(db, ticket):
    plaintext, record = token_service.create_upload_token(db, ticket["id"])
    assert record.last_used_at is None
    token_service.verify_token(db, ticket["id"], plaintext)
    db.refresh(record)
    assert record.last_used_at is not None

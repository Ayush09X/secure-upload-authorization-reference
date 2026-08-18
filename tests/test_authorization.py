"""Authorization matrix tests for the secure upload endpoints."""
from __future__ import annotations

from tests.conftest import token_from_url


def test_correct_ticket_and_token_returns_200(client, upload_link, ticket):
    token = token_from_url(upload_link["upload_url"])
    resp = client.get(f"/upload?t={ticket['id']}&token={token}")
    assert resp.status_code == 200
    assert str(ticket["id"]) in resp.text
    # The page must not leak the ticket email.
    assert "user@example.com" not in resp.text


def test_correct_ticket_wrong_token_returns_403(client, upload_link, ticket):
    resp = client.get(f"/upload?t={ticket['id']}&token=definitely-wrong-token")
    assert resp.status_code == 403


def test_token_from_ticket_a_fails_for_ticket_b(client, upload_link):
    other = client.post("/tickets", json={"email": "other@example.com"}).json()
    token = token_from_url(upload_link["upload_url"])
    resp = client.get(f"/upload?t={other['id']}&token={token}")
    assert resp.status_code == 403


def test_missing_token_returns_403(client, ticket):
    resp = client.get(f"/upload?t={ticket['id']}")
    assert resp.status_code == 403


def test_invalid_token_returns_403(client, ticket):
    resp = client.get(f"/upload?t={ticket['id']}&token=AAAA")
    assert resp.status_code == 403


def test_expired_token_returns_403(client, ticket):
    resp = client.post(
        f"/tickets/{ticket['id']}/upload-links", json={"expires_in_seconds": 1}
    )
    token = token_from_url(resp.json()["upload_url"])

    from datetime import datetime, timedelta, timezone

    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import UploadToken
    from app.security.token_service import hash_token

    db = SessionLocal()
    try:
        record = db.scalar(
            select(UploadToken).where(UploadToken.token_hash == hash_token(token))
        )
        record.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
    finally:
        db.close()

    resp = client.get(f"/upload?t={ticket['id']}&token={token}")
    assert resp.status_code == 403


def test_revoked_token_returns_403(client, upload_link, ticket):
    token = token_from_url(upload_link["upload_url"])
    revoke = client.post(f"/upload-links/{token}/revoke")
    assert revoke.status_code == 200
    assert revoke.json()["revoked"] is True
    resp = client.get(f"/upload?t={ticket['id']}&token={token}")
    assert resp.status_code == 403


def test_modified_ticket_id_returns_403(client, upload_link, ticket):
    token = token_from_url(upload_link["upload_url"])
    resp = client.get(f"/upload?t={ticket['id'] + 999}&token={token}")
    assert resp.status_code == 403


def test_ticket_id_alone_is_unauthorized(client, ticket):
    resp = client.get(f"/upload?t={ticket['id']}")
    assert resp.status_code == 403


def test_ticket_id_plus_email_is_unauthorized_on_secure_endpoint(client, ticket):
    # Email is identity information, not an authorization credential.
    resp = client.get(f"/upload?t={ticket['id']}&e=user@example.com")
    assert resp.status_code == 403

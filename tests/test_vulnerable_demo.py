"""Tests for the intentionally vulnerable LOCAL demo endpoint.

These tests are deliberately separated from the secure-implementation tests:
they document the INSECURE design (ticket_id + email as authorization) so it
can be contrasted with the token-based approach. Fake local data only.
"""
from __future__ import annotations

WARNING = "EDUCATIONAL VULNERABLE DEMONSTRATION — LOCAL ONLY"


def test_vulnerable_endpoint_grants_access_with_id_and_email(client):
    # This is the anti-pattern: knowing a predictable ticket ID and an email
    # address is enough to gain access. Fake local ticket only.
    resp = client.get("/demo/vulnerable-upload?t=1001&e=alice@example.test")
    assert resp.status_code == 200
    assert WARNING in resp.text


def test_vulnerable_endpoint_warns_prominently(client):
    resp = client.get("/demo/vulnerable-upload?t=1001&e=alice@example.test")
    assert "EDUCATIONAL VULNERABLE DEMONSTRATION" in resp.text
    assert "LOCAL ONLY" in resp.text


def test_vulnerable_endpoint_uses_fake_data_only(client):
    resp = client.get("/demo/vulnerable-upload?t=1001&e=alice@example.test")
    assert "example.test" in resp.text


def test_vulnerable_endpoint_rejects_unknown_combination(client):
    resp = client.get("/demo/vulnerable-upload?t=1001&e=wrong@example.test")
    assert resp.status_code == 403
    assert WARNING in resp.text


def test_secure_endpoint_rejects_the_same_credentials(client, ticket):
    # The credentials that succeed on the vulnerable demo (ID + email) must
    # fail on the secure endpoint, which requires a random token.
    resp = client.get(f"/upload?t={ticket['id']}&e=user@example.com")
    assert resp.status_code == 403

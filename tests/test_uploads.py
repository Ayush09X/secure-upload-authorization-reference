"""Secure file upload tests."""
from __future__ import annotations

import io
import os
import re

from app.config import settings
from tests.conftest import token_from_url


def _auth_params(upload_link, ticket):
    return {"t": ticket["id"], "token": token_from_url(upload_link["upload_url"])}


def test_authorized_upload(client, upload_link, ticket):
    resp = client.post(
        "/upload",
        params=_auth_params(upload_link, ticket),
        files={"file": ("notes.txt", io.BytesIO(b"hello ticket"), "text/plain")},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["ticket_id"] == ticket["id"]
    assert body["size_bytes"] == len(b"hello ticket")


def test_unauthorized_upload(client, ticket):
    resp = client.post(
        "/upload",
        params={"t": ticket["id"], "token": "wrong"},
        files={"file": ("notes.txt", io.BytesIO(b"x"), "text/plain")},
    )
    assert resp.status_code == 403


def test_oversized_file_rejected(client, upload_link, ticket):
    big = io.BytesIO(b"A" * (settings.max_upload_bytes + 1))
    resp = client.post(
        "/upload",
        params=_auth_params(upload_link, ticket),
        files={"file": ("big.txt", big, "text/plain")},
    )
    assert resp.status_code == 413


def test_invalid_extension_rejected(client, upload_link, ticket):
    resp = client.post(
        "/upload",
        params=_auth_params(upload_link, ticket),
        files={"file": ("evil.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    )
    assert resp.status_code == 400


def test_path_traversal_filename_not_used(client, upload_link, ticket):
    traversal = "../../etc/passwd.txt"
    resp = client.post(
        "/upload",
        params=_auth_params(upload_link, ticket),
        files={"file": (traversal, io.BytesIO(b"data"), "text/plain")},
    )
    assert resp.status_code == 201
    stored = resp.json()["stored_filename"]
    # The stored name must be server-generated and contain no path parts.
    assert "/" not in stored and "\\" not in stored and ".." not in stored
    assert stored != traversal


def test_successful_file_storage(client, upload_link, ticket):
    content = b"stored content"
    resp = client.post(
        "/upload",
        params=_auth_params(upload_link, ticket),
        files={"file": ("doc.pdf", io.BytesIO(content), "application/pdf")},
    )
    assert resp.status_code == 201
    stored = resp.json()["stored_filename"]
    with open(os.path.join(settings.upload_dir, stored), "rb") as fh:
        assert fh.read() == content


def test_server_generated_filename(client, upload_link, ticket):
    resp = client.post(
        "/upload",
        params=_auth_params(upload_link, ticket),
        files={"file": ("original-name.png", io.BytesIO(b"\x89PNG"), "image/png")},
    )
    assert resp.status_code == 201
    stored = resp.json()["stored_filename"]
    assert stored.endswith(".png")
    assert "original-name" not in stored
    # 16 random bytes -> 32 hex chars + extension.
    assert re.fullmatch(r"[0-9a-f]{32}\.png", stored)

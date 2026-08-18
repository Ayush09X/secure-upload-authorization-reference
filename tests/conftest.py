"""Shared test fixtures.

Environment variables are set BEFORE importing the app so the whole test
suite runs against a temporary local SQLite database and a temporary
uploads directory — no external systems involved.
"""
from __future__ import annotations

import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="secure-upload-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP}/test.db"
os.environ["UPLOAD_DIR"] = os.path.join(_TMP, "uploads")
os.environ["HMAC_SECRET_KEY"] = "test-only-hmac-key"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import SessionLocal, init_db
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def _create_schema():
    init_db()


@pytest.fixture()
def db() -> Session:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture()
def ticket(client: TestClient) -> dict:
    resp = client.post("/tickets", json={"email": "user@example.com"})
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture()
def upload_link(client: TestClient, ticket: dict) -> dict:
    resp = client.post(f"/tickets/{ticket['id']}/upload-links", json={})
    assert resp.status_code == 201
    return resp.json()


def token_from_url(upload_url: str) -> str:
    return upload_url.split("token=", 1)[1]

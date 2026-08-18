"""Application configuration loaded from environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_MAX_UPLOAD_BYTES = 10 * 1024 * 1024


@dataclass(frozen=True)
class Settings:
    database_url: str
    upload_dir: str
    hmac_secret_key: str
    max_upload_bytes: int


def get_settings() -> Settings:
    return Settings(
        database_url=os.environ.get("DATABASE_URL", "sqlite:///./app.db"),
        upload_dir=os.environ.get("UPLOAD_DIR", "./uploads"),
        hmac_secret_key=os.environ.get("HMAC_SECRET_KEY", ""),
        max_upload_bytes=int(os.environ.get("MAX_UPLOAD_BYTES", str(DEFAULT_MAX_UPLOAD_BYTES))),
    )


settings = get_settings()

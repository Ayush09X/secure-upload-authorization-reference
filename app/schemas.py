"""Pydantic request/response schemas."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class TicketCreate(BaseModel):
    email: EmailStr


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    created_at: datetime


class UploadLinkCreate(BaseModel):
    # Optional: when omitted a non-expiring token is created.
    expires_in_seconds: int | None = Field(default=None, gt=0)


class UploadLinkResponse(BaseModel):
    ticket_id: int
    upload_url: str
    expires_at: datetime | None


class RevokeResponse(BaseModel):
    revoked: bool
    revoked_at: datetime | None


class UploadResponse(BaseModel):
    ticket_id: int
    stored_filename: str
    size_bytes: int

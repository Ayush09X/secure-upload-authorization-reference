"""Secure ticket upload endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import UploadedFile
from app.schemas import UploadResponse
from app.security.authorization import authorize_upload
from app.security.file_validation import save_upload

router = APIRouter(tags=["uploads"])


def _authorize_or_403(db: Session, ticket_id: int, token: str | None) -> None:
    if token is None or not authorize_upload(db, ticket_id, token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")


@router.get("/upload")
def upload_page(
    t: int = Query(..., alias="t"),
    token: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> str:
    _authorize_or_403(db, t, token)
    return (
        "<!doctype html><html><body>"
        f"<h1>Upload for ticket {t}</h1>"
        f'<form method="post" enctype="multipart/form-data" action="/upload?t={t}&token={token}">'
        '<input type="file" name="file" required><button type="submit">Upload</button>'
        "</form></body></html>"
    )


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    t: int = Query(..., alias="t"),
    token: str | None = Query(default=None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> UploadResponse:
    _authorize_or_403(db, t, token)
    stored_filename, size_bytes = await save_upload(file)
    record = UploadedFile(
        ticket_id=t,
        stored_filename=stored_filename,
        content_type=file.content_type,
        size_bytes=size_bytes,
    )
    db.add(record)
    db.commit()
    return UploadResponse(ticket_id=t, stored_filename=stored_filename, size_bytes=size_bytes)


@router.post("/upload-links/{token}/revoke")
def revoke_token(token: str, db: Session = Depends(get_db)) -> dict:
    from app.security.token_service import revoke_upload_token

    record = revoke_upload_token(db, token)
    if record is None:
        raise HTTPException(status_code=404, detail="Upload link not found")
    return {"revoked": True, "revoked_at": record.revoked_at}

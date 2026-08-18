"""Ticket and upload-link endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Ticket
from app.schemas import TicketCreate, TicketResponse, UploadLinkCreate, UploadLinkResponse
from app.security.token_service import create_upload_token

router = APIRouter(tags=["tickets"])


@router.post("/tickets", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)) -> Ticket:
    ticket = Ticket(email=str(payload.email))
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


@router.post(
    "/tickets/{ticket_id}/upload-links",
    response_model=UploadLinkResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_upload_link(
    ticket_id: int,
    payload: UploadLinkCreate,
    db: Session = Depends(get_db),
) -> UploadLinkResponse:
    ticket = db.scalar(select(Ticket).where(Ticket.id == ticket_id))
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")

    token, record = create_upload_token(db, ticket_id, payload.expires_in_seconds)
    return UploadLinkResponse(
        ticket_id=ticket_id,
        upload_url=f"/upload?t={ticket_id}&token={token}",
        expires_at=record.expires_at,
    )

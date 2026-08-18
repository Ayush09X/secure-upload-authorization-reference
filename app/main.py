"""Secure Upload Authorization Reference — FastAPI application entry point.

Run locally:
    uvicorn app.main:app --reload
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import Response

from app.database import init_db
from app.routes import tickets, uploads, vulnerable_demo


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create the SQLite database and tables automatically at startup.
    init_db()
    yield


app = FastAPI(
    title="Secure Upload Authorization Reference",
    description=(
        "Reference implementation for replacing ticket_id + email "
        "authorization with random opaque upload tokens."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(tickets.router)
app.include_router(uploads.router)
app.include_router(vulnerable_demo.router)


@app.middleware("http")
async def security_headers(request: Request, call_next) -> Response:
    response = await call_next(request)
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok"}

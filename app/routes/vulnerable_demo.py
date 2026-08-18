"""Intentionally vulnerable local-only demonstration endpoint."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["educational-demo"])

FAKE_TICKETS = {1001: "alice@example.test", 1002: "bob@example.test"}
WARNING = "EDUCATIONAL VULNERABLE DEMONSTRATION — LOCAL ONLY"


@router.get("/demo/vulnerable-upload", response_class=HTMLResponse)
def vulnerable_upload_demo(
    t: int = Query(..., alias="t"),
    e: str = Query(..., alias="e"),
) -> str:
    if FAKE_TICKETS.get(t) != e:
        return HTMLResponse(
            content=f"<h1>{WARNING}</h1><p>Forbidden.</p>",
            status_code=403,
        )
    return (
        "<!doctype html><html><body>"
        f"<h1>{WARNING}</h1>"
        f"<p>Fake ticket {t} accepted using ticket ID + email ({e}).</p>"
        "<p>This intentionally demonstrates an insecure authorization pattern.</p>"
        "</body></html>"
    )

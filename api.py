"""Public-facing report ingestion API. Expose this port to the internet."""

import hmac
import logging
import os
import sqlite3
from datetime import datetime, timezone
from typing import Literal

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from db import check, get_db

log = logging.getLogger("uvicorn.error")

# No interactive docs or schema on the public port.
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

TOKEN = os.environ.get("BUG_REPORT_TOKEN", "")

# A report is a few KB at most; anything bigger is refused before it is read.
MAX_BODY_BYTES = 64 * 1024

CATEGORIES = ("Bug", "Feedback", "Suggestion", "Crash")


class ReportIn(BaseModel):
    category: Literal[CATEGORIES]
    description: str = Field(min_length=1, max_length=8000)
    os: str | None = Field(default=None, max_length=200)
    engine_version: str | None = Field(default=None, max_length=200)
    timestamp: str | None = Field(default=None, max_length=64)


@app.middleware("http")
async def limit_body_size(request: Request, call_next):
    if request.method == "POST":
        length = request.headers.get("content-length")
        if length is None:
            return JSONResponse({"detail": "Length Required"}, status_code=411)
        if not length.isdigit() or int(length) > MAX_BODY_BYTES:
            return JSONResponse({"detail": "Request too large"}, status_code=413)
    return await call_next(request)


def _token_from(authorization: str | None, auth: str | None) -> str | None:
    if authorization:
        scheme, _, value = authorization.partition(" ")
        if scheme.lower() == "bearer" and value:
            return value.strip()
    if auth:
        # Older game builds send the token in the query string, which ends up
        # in proxy access logs. Still accepted until those builds are gone.
        log.warning("report authenticated with deprecated ?auth= query parameter")
        return auth
    return None


@app.get("/health")
def health():
    """For the container health check: 200 only while the database can be read."""
    try:
        check()
    except sqlite3.Error:
        log.exception("health check failed")
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return {"ok": True}


@app.post("/api/report")
def submit_report(
    report: ReportIn,
    authorization: str | None = Header(default=None),
    auth: str | None = Query(default=None),
):
    supplied = _token_from(authorization, auth)
    if not TOKEN or not supplied or not hmac.compare_digest(supplied.encode(), TOKEN.encode()):
        raise HTTPException(status_code=401, detail="Unauthorized")

    db = get_db()
    db.execute(
        "INSERT INTO reports (received_at, category, description, os, engine_version, client_timestamp) VALUES (?, ?, ?, ?, ?, ?)",
        (
            datetime.now(timezone.utc).isoformat(),
            report.category,
            report.description,
            report.os,
            report.engine_version,
            report.timestamp,
        ),
    )
    db.commit()
    db.close()
    return {"success": True}

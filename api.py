"""Public-facing report ingestion API. Expose this port to the internet."""

import os
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from db import get_db

app = FastAPI()

TOKEN = os.environ.get("BUG_REPORT_TOKEN", "")


class ReportIn(BaseModel):
    category: str
    description: str
    os: str | None = None
    engine_version: str | None = None
    timestamp: str | None = None


@app.post("/api/report")
def submit_report(report: ReportIn, auth: str = Query(...)):
    if not TOKEN or auth != TOKEN:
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

"""Private report viewer. Keep on local network only."""

import logging
import sqlite3
from html import escape
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from db import check, get_db

log = logging.getLogger("uvicorn.error")

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

BADGE_COLORS = {
    "Bug": "#dc3545",
    "Crash": "#7c1d1d",
    "Feedback": "#0d6efd",
    "Suggestion": "#198754",
}


@app.get("/health")
def health():
    """For the container health check: 200 only while the database can be read."""
    try:
        check()
    except sqlite3.Error:
        log.exception("health check failed")
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return {"ok": True}


@app.get("/", response_class=HTMLResponse)
def index(request: Request, filter: str = "all"):
    return view_reports(request, filter)


def _same_origin(request: Request) -> bool:
    """Refuse cross-site form posts: a page elsewhere must not toggle reports."""
    source = request.headers.get("origin") or request.headers.get("referer")
    if not source:
        return True
    return urlsplit(source).netloc == request.headers.get("host")


@app.post("/reports/{report_id}/toggle")
def toggle_report(report_id: int, request: Request):
    if not _same_origin(request):
        raise HTTPException(status_code=403, detail="Cross-origin request refused")
    db = get_db()
    db.execute("UPDATE reports SET resolved = 1 - resolved WHERE id = ?", (report_id,))
    db.commit()
    db.close()
    return RedirectResponse(url="/reports", status_code=303)


@app.get("/reports", response_class=HTMLResponse)
def view_reports(request: Request, filter: str = "all"):
    if filter not in ("all", "open", "resolved"):
        filter = "all"
    db = get_db()
    if filter == "open":
        rows = db.execute("SELECT * FROM reports WHERE resolved = 0 ORDER BY id DESC").fetchall()
    elif filter == "resolved":
        rows = db.execute("SELECT * FROM reports WHERE resolved = 1 ORDER BY id DESC").fetchall()
    else:
        rows = db.execute("SELECT * FROM reports ORDER BY id DESC").fetchall()
    db.close()

    table_rows = ""
    for r in rows:
        # Report fields come from the public API: escape every one of them.
        color = BADGE_COLORS.get(r["category"], "#6c757d")
        checked = "checked" if r["resolved"] else ""
        table_rows += f"""
        <tr>
            <td>{r["id"]}</td>
            <td><span class="badge" style="background:{color}">{escape(r["category"])}</span></td>
            <td class="desc">{escape(r["description"])}</td>
            <td>{escape(r["os"] or "")}</td>
            <td>{escape(r["engine_version"] or "")}</td>
            <td>{escape(r["received_at"])}</td>
            <td>
                <form method="post" action="/reports/{r["id"]}/toggle">
                    <input type="checkbox" onchange="this.form.submit()" {checked}>
                </form>
            </td>
        </tr>"""

    active = {"all": "", "open": "", "resolved": ""}
    active[filter] = "active"

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Bug Reports</title>
<style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #1a1a2e; color: #e0e0e0; padding: 2rem; }}
    h1 {{ margin-bottom: 1rem; color: #fff; }}
    .tabs {{ display: flex; gap: .5rem; margin-bottom: 1.5rem; }}
    .tabs a {{ padding: .5rem 1rem; border-radius: 6px; text-decoration: none; color: #aaa; background: #16213e; }}
    .tabs a.active {{ background: #0f3460; color: #fff; }}
    table {{ width: 100%; border-collapse: collapse; background: #16213e; border-radius: 8px; overflow: hidden; }}
    th, td {{ padding: .75rem 1rem; text-align: left; border-bottom: 1px solid #1a1a2e; }}
    th {{ background: #0f3460; color: #fff; }}
    tr:hover {{ background: #1a1a40; }}
    .badge {{ padding: .25rem .6rem; border-radius: 4px; color: #fff; font-size: .85rem; font-weight: 600; }}
    .desc {{ max-width: 400px; word-wrap: break-word; }}
    input[type=checkbox] {{ width: 18px; height: 18px; cursor: pointer; }}
</style>
</head>
<body>
    <h1>Bug Reports</h1>
    <div class="tabs">
        <a href="/reports?filter=all" class="{active["all"]}">All</a>
        <a href="/reports?filter=open" class="{active["open"]}">Open</a>
        <a href="/reports?filter=resolved" class="{active["resolved"]}">Resolved</a>
    </div>
    <table>
        <thead>
            <tr>
                <th>ID</th>
                <th>Category</th>
                <th>Description</th>
                <th>OS</th>
                <th>Engine</th>
                <th>Received</th>
                <th>Resolved</th>
            </tr>
        </thead>
        <tbody>{table_rows}</tbody>
    </table>
</body>
</html>"""
    return HTMLResponse(content=html)

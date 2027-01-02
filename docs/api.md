# API reference

Two services, one SQLite database. The API ingests reports; the viewer is a
human triage page.

## Authentication

Send the shared token as a header:

```
Authorization: Bearer <BUG_REPORT_TOKEN>
```

A legacy form, `POST /api/report?auth=<token>`, is still accepted for old
clients, but it puts the token in proxy access logs and logs a warning on the
server. Do not use it for new clients.

## POST /api/report

Public endpoint for report ingestion.

JSON body:

| Field | Required | Limits |
|-------|----------|--------|
| `category` | yes | One of `Bug`, `Crash`, `Feedback`, `Suggestion` |
| `description` | yes | 1–8000 characters |
| `os` | no | At most 200 characters |
| `engine_version` | no | At most 200 characters |
| `timestamp` | no | At most 64 characters (client-side clock value) |

Responses:

| Status | Body | When |
|--------|------|------|
| 200 | `{"success": true}` | Report stored |
| 401 | `{"detail": "Unauthorized"}` | Missing or wrong token |
| 411 | `{"detail": "Length Required"}` | POST without `Content-Length` |
| 413 | `{"detail": "Request too large"}` | Body over 64 KB |
| 422 | FastAPI validation error | Field missing or out of range |

Example:

```bash
curl -X POST http://127.0.0.1:8080/api/report \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"category": "Crash", "description": "Crash on load screen", "os": "Windows 11"}'
```

There are deliberately no `/docs`, `/redoc` or `/openapi.json` endpoints on
either service: the public port should not advertise its surface.

## Viewer endpoints

The viewer binds to loopback by default and has no login.

| Endpoint | Purpose |
|----------|---------|
| `GET /` and `GET /reports` | Report table, newest first |
| `GET /reports?filter=all\|open\|resolved` | Same table, filtered by resolved state |
| `POST /reports/{id}/toggle` | Flip a report's resolved flag; form posts from the page |

The viewer escapes every report field before rendering, and refuses cross-site
posts to the toggle endpoint (it checks `Origin`/`Referer` against the host).

## Wiring a client

Any HTTP client that can send a JSON POST works. The game client this server
was built for sends the report from:

- `Autoload/GameManager/Scripts/BugReportService.cs` — builds and sends the POST
- `Scripts/UI/Compendium/BugReportUI.cs` — the in-game form UI

Set the endpoint URL and bearer token in `BugReportService.cs` to match your
server.

## Database schema

Single table, auto-created on first use:

```sql
CREATE TABLE reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    received_at TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    os TEXT,
    engine_version TEXT,
    client_timestamp TEXT,
    resolved INTEGER DEFAULT 0
);
```
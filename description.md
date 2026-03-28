# Bug Report Server

Self-hosted bug report receiver and viewer for Astracide. Receives POST requests from the in-game bug report form and provides a web viewer to browse/triage reports.

## Stack

- Python 3.10+
- FastAPI + Uvicorn
- SQLite (auto-created, zero config)

## Dependencies

```
pip install fastapi uvicorn
```

## Configuration

Single environment variable:

```
export BUG_REPORT_TOKEN="your-secret-token-here"
```

This must match the `BEARER_TOKEN` constant in `Autoload/GameManager/Scripts/BugReportService.cs` in the game project.

## Running

```
uvicorn main:app --host 0.0.0.0 --port 8080
```

SQLite database (`reports.db`) is created automatically in the working directory on first request.

## Endpoints

### POST /api/report?auth=TOKEN

Game-facing endpoint. Expose this port to the internet (or tunnel it).

**Request body (JSON):**

```json
{
  "category": "Bug",
  "description": "Game crashes when opening inventory after slot machine",
  "os": "Linux 6.1.0-43-amd64",
  "engine_version": "4.6.stable.mono",
  "timestamp": "2026-03-27T14:30:00Z"
}
```

**Auth:** Token passed as `auth` query parameter (not header — keeps it simple for Godot's HttpRequest node).

**Response:** `{"success": true}` on 200, `{"detail": "Unauthorized"}` on 401.

### GET /reports

Web viewer. Keep this private (don't expose to the internet). Serves an HTML page with:

- Table of all reports sorted newest first
- Filter tabs: All / Open / Resolved
- Checkbox per report to toggle resolved status
- Color-coded category badges (Bug=red, Crash=dark red, Feedback=blue, Suggestion=green)

### POST /reports/{id}/toggle

Called by the viewer checkbox. Toggles the resolved flag on a report. Redirects back to /reports.

## Database Schema

Single table, auto-created:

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

## Game-Side Integration

The game client is already wired up in:

- `Autoload/GameManager/Scripts/BugReportService.cs` — static class that sends the POST request
- `Scripts/UI/Compendium/BugReportUI.cs` — form UI with category dropdown, description field, submit button

To connect: set `ENDPOINT_URL` and `BEARER_TOKEN` in `BugReportService.cs` to match your server.

## Deployment Notes

- Run behind a reverse proxy (nginx/caddy) if you want HTTPS on the POST endpoint
- The viewer at /reports has no auth — keep it on a private port or behind proxy auth
- SQLite is fine for this volume; no need for postgres unless you're getting thousands of reports
- Back up `reports.db` periodically if you care about persistence

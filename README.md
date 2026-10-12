# Bug Report Server

Self-hosted bug report receiver and viewer for Astracide. Two separate services — a public API for ingesting reports from the game client, and a private web viewer for browsing and triaging them.

## Architecture

| Service | Port | Binding | Purpose |
|---------|------|---------|---------|
| `api` | 8080 | `0.0.0.0` (public) | Receives POST requests from in-game bug report form |
| `viewer` | 8081 | `127.0.0.1` (local only) | Web UI for browsing/resolving reports |

Both services share a single SQLite database.

## Quick Start (Docker)

```bash
cp .env.example .env
# Set your token in .env
docker compose up -d
```

## Quick Start (Local)

```bash
pip install -r requirements.txt
export BUG_REPORT_TOKEN="your-secret-token-here"

# Terminal 1 — public API
uvicorn api:app --host 0.0.0.0 --port 8080

# Terminal 2 — private viewer
uvicorn viewer:app --host 127.0.0.1 --port 8081
```

## Configuration

| Variable | Required | Description |
|----------|----------|-------------|
| `BUG_REPORT_TOKEN` | Yes | Shared secret — must match `BEARER_TOKEN` in `BugReportService.cs` |
| `API_BIND` | No | Host address and port for the API (default `8080`, all interfaces) |
| `VIEWER_BIND` | No | Host address and port for the viewer (default `127.0.0.1:8081`) |
| `DB_PATH` | No | SQLite path (default: `reports.db`, Docker uses `/app/data/reports.db`) |

## API

### POST /api/report

Send the token as `Authorization: Bearer TOKEN`.

```json
{
  "category": "Bug",
  "description": "Game crashes when opening inventory after slot machine",
  "os": "Linux 6.1.0-43-amd64",
  "engine_version": "4.6.stable.mono",
  "timestamp": "2026-03-27T14:30:00Z"
}
```

Returns `{"success": true}` on 200, `{"detail": "Unauthorized"}` on 401.

Limits: `category` must be one of Bug, Crash, Feedback, Suggestion;
`description` is 1-8000 characters; `os` and `engine_version` at most 200;
`timestamp` at most 64. A violation returns 422. Bodies over 64 KB are refused
with 413, and a POST without `Content-Length` with 411.

The old form `POST /api/report?auth=TOKEN` still works for game builds that
send it, but it puts the token in proxy access logs and logs a warning. Remove
it once no released build uses it.

There are no `/docs`, `/redoc` or `/openapi.json` endpoints.

## Viewer

Browse to `http://127.0.0.1:8081` to see reports. Features:

- Filter tabs: All / Open / Resolved
- Checkbox to toggle resolved status
- Color-coded category badges (Bug, Crash, Feedback, Suggestion)

The viewer has no login. All report fields are HTML-escaped, and the toggle
form refuses cross-site posts.

To reach it from other LAN machines, set `VIEWER_BIND` in `.env` to the host's
LAN address, e.g. `VIEWER_BIND=192.168.50.149:8081`. Avoid a bare `8081`: that
also publishes the viewer on the host's global IPv6 address.

## Running as non-root

The image runs as uid 10001. A `dbdata` volume created by an older image is
owned by root, so chown it once before deploying this version:

```bash
sudo chown -R 10001:10001 "$(docker volume inspect -f '{{ .Mountpoint }}' bugreportserver_dbdata)"
```

## Tests

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q tests
```

## Deployment

- Put a reverse proxy (nginx/caddy) in front of port 8080 if you want HTTPS
- Only forward/tunnel port 8080 to the internet — keep 8081 private
- Back up the SQLite DB periodically if you care about persistence

## Game-Side Integration

The game client is wired up in:

- `Autoload/GameManager/Scripts/BugReportService.cs` — sends the POST request
- `Scripts/UI/Compendium/BugReportUI.cs` — form UI

Set `ENDPOINT_URL` and `BEARER_TOKEN` in `BugReportService.cs` to match your server.

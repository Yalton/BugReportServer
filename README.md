# Bug Report Server

Self-hosted bug report receiver and triage viewer: a public API that takes reports sent from inside a game or app, and a private web viewer for browsing and resolving them.

![The Bug Report Server viewer showing sample reports](docs/img/viewer.png)

## Who it is for

You ship a game or app and want players to report bugs from inside it, without
sending them to an issue tracker. This server gives you one endpoint to post
to and one page to triage from: filter open vs. resolved, mark reports done.

Do **not** use it when you need per-user accounts, attachments, comments, or
notifications — it is a single shared token and a flat report table by design.
For that, a hosted issue tracker is the right tool.

## Quick start

The repository is private, so clone it first and run from the clone.

**Docker** (the deployed path):

```bash
cp .env.example .env
# Edit .env and set BUG_REPORT_TOKEN to a secret of your choosing.
docker compose up -d --build
```

This starts two services sharing one SQLite database:

- the **API** on port 8080, for clients sending reports
- the **viewer** on 127.0.0.1:8081, for you to triage from

**Without Docker:**

```bash
pip install -r requirements.txt
export BUG_REPORT_TOKEN="your-secret-token-here"

# Terminal 1 — public API
uvicorn api:app --host 0.0.0.0 --port 8080

# Terminal 2 — private viewer
uvicorn viewer:app --host 127.0.0.1 --port 8081
```

### Connect a client

Point your client at `POST http://<your-host>:8080/api/report` with the token
as `Authorization: Bearer <token>` and a JSON body. Field list, limits and
error codes: [docs/api.md](docs/api.md).

## An example

Send a report from anywhere that can make an HTTP request:

```bash
curl -X POST http://127.0.0.1:8080/api/report \
  -H "Authorization: Bearer your-secret-token-here" \
  -H "Content-Type: application/json" \
  -d '{"category": "Bug",
       "description": "Game crashes when opening inventory after the slot machine mini-game",
       "os": "Linux 6.1.0-43-amd64",
       "engine_version": "4.6.stable.mono"}'
```

```json
{"success": true}
```

The report now appears in the viewer at `http://127.0.0.1:8081`, newest
first, with a color-coded category badge. Tick its checkbox to mark it
resolved. A wrong token gets `{"detail": "Unauthorized"}` with status 401.

## Configuration

All settings are environment variables, normally set in `.env` next to the
compose file:

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| `BUG_REPORT_TOKEN` | yes | — | Shared secret clients must present |
| `API_BIND` | no | `8080` | Host:port the API publishes on |
| `VIEWER_BIND` | no | `127.0.0.1:8081` | Host:port the viewer publishes on |
| `DB_PATH` | no | `reports.db` | SQLite file location |

The database is one SQLite file: back it up by copying it while the server is
stopped, or by copying the `dbdata` volume. Upgrade by pulling and rebuilding;
the schema is created automatically and never migrated away. Full reference,
bind-address guidance and the one-time volume fix for the non-root image:
[docs/configuration.md](docs/configuration.md).

## Status and known limits

Stable and in use: the API is hardened (body-size limits, escaped viewer
output, cross-site posts refused) and covered by tests.

Known limits:

- The viewer has **no login**. Keep it on a private bind; never expose it.
- One shared token, no accounts, no rate limiting beyond body-size caps.
- No attachments, comments, notifications or per-report pages.
- SQLite only. Fine for this volume; not a substitute for a real database at
  thousands of reports.
- A legacy `?auth=TOKEN` query parameter is still accepted for old clients.
  It leaks the token into proxy logs and will be removed.

## Development

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q tests
```

## License

MIT. See [LICENSE](LICENSE).
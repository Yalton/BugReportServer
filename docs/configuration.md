# Configuration reference

All settings are environment variables. With Docker Compose they live in a
`.env` file next to `docker-compose.yml` (gitignored); run locally, export
them or use whatever mechanism your process manager provides.

## Variables

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| `BUG_REPORT_TOKEN` | yes | — | Shared secret. Clients must present it as `Authorization: Bearer <token>`. Requests without it, or with a different value, get 401. If it is empty the API refuses every report. |
| `API_BIND` | no | `8080` | Host address and port the public API publishes on. A bare port binds all interfaces. |
| `VIEWER_BIND` | no | `127.0.0.1:8081` | Host address and port the viewer publishes on. Loopback by default, which is what you want: the viewer has no login. |
| `DB_PATH` | no | `reports.db` (Docker: `/app/data/reports.db`) | SQLite file. Created automatically on first use, including the table. |

## Choosing bind addresses

- Keep `VIEWER_BIND` on loopback unless you need the viewer from other
  machines. To publish it on your LAN, set it to the host's LAN address, e.g.
  `VIEWER_BIND=<host-LAN-address>:8081`.
- Avoid a bare port number (`8081`) for the viewer: that publishes it on every
  interface of the host, including its global IPv6 address.
- Same logic for the API: if it sits behind a LAN reverse proxy, bind it to
  the LAN address rather than to all interfaces.

## Running the Docker image as non-root

The image runs as uid 10001. A `dbdata` volume created by an older, root-owned
image keeps root ownership, and the new container cannot write to it. Fix it
once, before deploying the non-root image:

```bash
sudo chown -R 10001:10001 "$(docker volume inspect -f '{{ .Mountpoint }}' <compose-project>_dbdata)"
```

Replace `<compose-project>` with the project name Docker Compose uses (the
directory name, or the `-p` value).

## Backup and restore

The whole state is one SQLite file:

- **Backup:** stop the server, copy the file (or `docker run --rm -v
  <compose-project>_dbdata:/data busybox cp /data/reports.db -` style extraction
  if you cannot stop it cleanly). A hot copy risks a torn write; prefer stopping.
- **Restore:** stop the server, put the file back at `DB_PATH` (or into the
  volume), start the server.

## Upgrading

Pull the new code and rebuild (`docker compose up -d --build`). The table is
created if missing and no destructive migration runs, so old databases open
as-is.
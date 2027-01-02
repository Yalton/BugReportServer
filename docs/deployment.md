# Deployment notes

The server is two uvicorn services from one image; Docker Compose runs both
with a shared volume.

## Ports and exposure

- Port **8080** (API) is the only one meant to be reachable from outside.
- Port **8081** (viewer) has no authentication. Keep it on loopback or a
  private network; never forward it to the internet.
- If a remote player or client must reach the API, put a reverse proxy
  (nginx, caddy) in front of port 8080 for HTTPS and forward only that.

## Reverse proxy example (caddy)

```
report.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

Point the proxy at the address the API is bound to (see
[configuration.md](configuration.md)).

## Operations

- Back up the SQLite file periodically; see
  [configuration.md](configuration.md#backup-and-restore).
- The container runs as uid 10001. If an existing data volume was created by
  an older root-owned image, do the one-time chown described in
  [configuration.md](configuration.md#running-the-docker-image-as-non-root).
- Restart policy in the compose file is `unless-stopped`.
from conftest import TOKEN

REPORT = {
    "category": "Bug",
    "description": "Crash when opening inventory",
    "os": "Linux 6.1",
    "engine_version": "4.6.stable.mono",
    "timestamp": "2026-03-27T14:30:00Z",
}


def test_bearer_header_accepted(api_client):
    r = api_client.post("/api/report", json=REPORT, headers={"Authorization": f"Bearer {TOKEN}"})
    assert r.status_code == 200
    assert r.json() == {"success": True}


def test_query_token_still_accepted_for_old_clients(api_client):
    r = api_client.post(f"/api/report?auth={TOKEN}", json=REPORT)
    assert r.status_code == 200


def test_missing_or_wrong_token_rejected(api_client):
    assert api_client.post("/api/report", json=REPORT).status_code == 401
    r = api_client.post("/api/report", json=REPORT, headers={"Authorization": "Bearer nope"})
    assert r.status_code == 401
    assert api_client.post("/api/report?auth=nope", json=REPORT).status_code == 401


def test_oversized_description_rejected(api_client):
    big = dict(REPORT, description="x" * 20_000)
    r = api_client.post("/api/report", json=big, headers={"Authorization": f"Bearer {TOKEN}"})
    assert r.status_code == 422


def test_unknown_category_rejected(api_client):
    bad = dict(REPORT, category="<b>x</b>")
    r = api_client.post("/api/report", json=bad, headers={"Authorization": f"Bearer {TOKEN}"})
    assert r.status_code == 422


def test_body_over_limit_refused_before_parsing(api_client):
    r = api_client.post(
        "/api/report",
        content=b"{" + b" " * (70 * 1024) + b"}",
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
    )
    assert r.status_code == 413


def test_docs_and_schema_hidden(api_client):
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert api_client.get(path).status_code == 404

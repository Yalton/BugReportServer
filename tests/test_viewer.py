from conftest import TOKEN


def _submit(api_client, **fields):
    report = {"category": "Bug", "description": "ok"}
    report.update(fields)
    r = api_client.post("/api/report", json=report, headers={"Authorization": f"Bearer {TOKEN}"})
    assert r.status_code == 200


def test_report_fields_are_escaped(api_client, viewer_client):
    _submit(
        api_client,
        description="<script>alert(1)</script>",
        os="<img src=x onerror=alert(2)>",
        engine_version='"><svg onload=alert(3)>',
    )
    body = viewer_client.get("/reports").text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body
    assert "<script>alert" not in body
    assert "<img src=x" not in body
    assert "<svg onload" not in body


def test_unknown_filter_falls_back_to_all(api_client, viewer_client):
    _submit(api_client)
    r = viewer_client.get("/reports?filter=<x>")
    assert r.status_code == 200
    assert "<x>" not in r.text


def test_cross_origin_toggle_refused(api_client, viewer_client):
    _submit(api_client)
    r = viewer_client.post(
        "/reports/1/toggle", headers={"Origin": "https://evil.example"}, follow_redirects=False
    )
    assert r.status_code == 403


def test_same_origin_toggle_allowed(api_client, viewer_client):
    _submit(api_client)
    r = viewer_client.post(
        "/reports/1/toggle", headers={"Origin": "http://testserver"}, follow_redirects=False
    )
    assert r.status_code == 303
    r = viewer_client.post("/reports/1/toggle", follow_redirects=False)
    assert r.status_code == 303

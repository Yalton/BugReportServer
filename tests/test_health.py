import pytest


@pytest.mark.parametrize("client", ["api_client", "viewer_client"])
def test_health_follows_the_database(client, db_path, request):
    http = request.getfixturevalue(client)
    assert http.get("/health").status_code == 200

    db_path.write_bytes(b"this is not a database" * 100)
    r = http.get("/health")
    assert r.status_code == 503
    assert str(db_path) not in r.text

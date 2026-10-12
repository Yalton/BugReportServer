import importlib
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

TOKEN = "test-token-0123456789abcdef"


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "reports.db"
    monkeypatch.setenv("DB_PATH", str(path))
    monkeypatch.setenv("BUG_REPORT_TOKEN", TOKEN)
    import db

    importlib.reload(db)
    return path


@pytest.fixture
def api_client(db_path):
    import api

    importlib.reload(api)
    return TestClient(api.app)


@pytest.fixture
def viewer_client(db_path):
    import viewer

    importlib.reload(viewer)
    return TestClient(viewer.app)

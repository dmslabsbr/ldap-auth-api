from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app, get_version


def test_version_file_exists():
    assert Path("VERSION").exists(), "VERSION file is required"


def test_home_includes_versao():
    client = TestClient(app)
    resp = client.get("/")
    assert resp.status_code == 200
    assert "versão:" in resp.text.lower()

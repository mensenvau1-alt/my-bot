import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DB_FILE = ROOT / "test_animeverse.db"
if DB_FILE.exists():
    DB_FILE.unlink()

os.environ.update({
    "APP_ENV": "test",
    "DATABASE_URL": f"sqlite+aiosqlite:///{DB_FILE}",
    "SECRET_KEY": "test-secret-key",
    "DEV_AUTH": "true",
    "ADMIN_EMAIL": "admin@test.local",
    "ADMIN_PASSWORD": "testpass123",
    "BOT_TOKEN": "",
    "REDIS_URL": "",
    "UPLOAD_DIR": str(ROOT / "test_uploads"),
    "BACKEND_URL": "http://testserver",
})

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client
    if DB_FILE.exists():
        DB_FILE.unlink()


@pytest.fixture(scope="session")
def user_token(client):
    resp = client.post("/api/auth/dev", json={"telegram_id": 700000111, "first_name": "Tester"})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


@pytest.fixture(scope="session")
def admin_token(client):
    resp = client.post("/api/admin/auth/login",
                       json={"email": "admin@test.local", "password": "testpass123"})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]

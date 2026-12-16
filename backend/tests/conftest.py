"""Shared fixtures. Env vars are set BEFORE any app module is imported,
because app/database.py reads MANA_DB_PATH / MANA_UPLOAD_DIR at import time."""
import base64
import os
import shutil
import sys
import tempfile

_SESSION_DIR = tempfile.mkdtemp(prefix="mana_tests_")
os.environ["MANA_DB_PATH"] = os.path.join(_SESSION_DIR, "session.db")
os.environ["MANA_UPLOAD_DIR"] = os.path.join(_SESSION_DIR, "uploads")
os.environ.pop("MANA_ADMIN_USERNAME", None)
os.environ.pop("MANA_ADMIN_PASSWORD", None)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import database  # noqa: E402
from app.main import app  # noqa: E402

UPLOAD_DIR = database.UPLOAD_DIR
ADMIN = ("admin", "admin123")

# Minimal valid image headers (the API sniffs magic bytes).
JPG_BYTES = b"\xff\xd8\xff\xe0" + b"\x00" * 100
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100


def basic(user: str, password: str) -> dict:
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


ADMIN_HEADERS = basic(*ADMIN)


@pytest.fixture(autouse=True)
def _reset_login_limits():
    """Each test starts with no remembered wrong logins."""
    from app.admin_auth import reset_login_limits

    reset_login_limits()
    yield
    reset_login_limits()


@pytest.fixture
def db_file(tmp_path, monkeypatch):
    """Fresh SQLite file per test (get_conn reads database.DB_PATH at call time)."""
    path = str(tmp_path / "test.db")
    monkeypatch.setattr(database, "DB_PATH", path)
    return path


@pytest.fixture
def client(db_file):
    with TestClient(app) as c:
        yield c


_phone_counter = [0]


def unique_phone() -> str:
    _phone_counter[0] += 1
    return f"98{_phone_counter[0]:08d}"


def register(client, **overrides):
    data = {
        "name": "Test Worker",
        "phone": unique_phone(),
        "category_slug": "electrician",
        "village": "testpur",
        "experience_years": "5",
    }
    files = overrides.pop("files", None)
    data.update(overrides)
    data = {k: v for k, v in data.items() if v is not None}
    return client.post("/api/workers", data=data, files=files)


def approve(client, worker_id: int, status: str = "approved"):
    r = client.patch(
        f"/api/admin/workers/{worker_id}",
        json={"approval_status": status},
        headers=ADMIN_HEADERS,
    )
    assert r.status_code == 200, r.text
    return r.json()


def make_approved(client, **overrides) -> dict:
    r = register(client, **overrides)
    assert r.status_code == 201, r.text
    return approve(client, r.json()["id"])


def pytest_sessionfinish(session, exitstatus):
    shutil.rmtree(_SESSION_DIR, ignore_errors=True)

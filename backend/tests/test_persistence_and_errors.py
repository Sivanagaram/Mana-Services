import sqlite3

import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app
from conftest import ADMIN_HEADERS, register

SQLITE_ONLY = pytest.mark.skipif(database.IS_POSTGRES, reason="checks the SQLite file directly")


def test_data_survives_restart(db_file):
    with TestClient(app) as c1:
        w = register(c1, name="Persistent Person").json()
        c1.patch(f"/api/admin/workers/{w['id']}", json={"approval_status": "approved"}, headers=ADMIN_HEADERS)
        c1.post(f"/api/workers/{w['id']}/reviews", json={"rating": 5, "device_id": "device-persist"})
        n_workers = len(c1.get("/api/workers").json())

    # new app lifespan (init_db again) on the same file
    with TestClient(app) as c2:
        got = c2.get(f"/api/workers/{w['id']}")
        assert got.status_code == 200
        assert got.json()["name"] == "Persistent Person" and got.json()["review_count"] == 1
        assert len(c2.get("/api/workers").json()) == n_workers  # seed not re-added
        assert c2.post(f"/api/workers/{w['id']}/reviews",
                       json={"rating": 1, "device_id": "device-persist"}).status_code == 409

    # raw reconnect (SQLite file only)
    if database.IS_POSTGRES:
        return
    conn = sqlite3.connect(db_file)
    try:
        assert conn.execute("SELECT name FROM workers WHERE id = ?", (w["id"],)).fetchone()[0] == "Persistent Person"
    finally:
        conn.close()


@SQLITE_ONLY
def test_old_schema_migration(db_file):
    conn = sqlite3.connect(db_file)
    conn.executescript(
        "CREATE TABLE workers (id INTEGER PRIMARY KEY, name TEXT, phone TEXT, is_active INTEGER);"
        "INSERT INTO workers (name, phone, is_active) VALUES ('Old', '9999999999', 1);"
    )
    conn.close()
    with TestClient(app) as c:
        ws = c.get("/api/workers").json()
        assert ws and all("approval_status" in w for w in ws)


@pytest.mark.parametrize("method,path,kwargs,status", [
    ("get", "/api/workers/999999", {}, 404),
    ("get", "/api/workers/999999/reviews", {}, 404),
    ("post", "/api/workers", {"data": {"name": "A"}}, 400),
    ("post", "/api/workers", {"data": {"name": "Good Name", "phone": "123"}}, 400),
    ("post", "/api/workers/1/reviews", {"json": {"rating": 9, "device_id": "device-err-1"}}, 400),
    ("post", "/api/admin/check", {}, 401),
])
def test_error_detail_bilingual(client, method, path, kwargs, status):
    r = getattr(client, method)(path, **kwargs)
    assert r.status_code == status
    detail = r.json()["detail"]
    assert isinstance(detail, str) and " / " in detail
    en, te = detail.split(" / ", 1)
    assert en.isascii() and not te.isascii()

import os
from contextlib import closing

import pytest

from app import database
from conftest import ADMIN_HEADERS, JPG_BYTES, UPLOAD_DIR, basic, make_approved, register

H = ADMIN_HEADERS


def patch(client, wid, body, headers=H):
    return client.patch(f"/api/admin/workers/{wid}", json=body, headers=headers)


# ---------- auth ----------

ADMIN_CALLS = [
    ("post", "/api/admin/check"),
    ("get", "/api/admin/workers"),
    ("patch", "/api/admin/workers/1"),
    ("delete", "/api/admin/workers/1"),
    ("get", "/api/admin/reviews"),
    ("delete", "/api/admin/reviews/1"),
]


@pytest.mark.parametrize("method,path", ADMIN_CALLS)
@pytest.mark.parametrize("headers", [None, basic("admin", "wrong"), basic("nobody", "admin123"),
                                     {"Authorization": "Bearer abc"}])
def test_admin_401(client, method, path, headers):
    kwargs = {"headers": headers or {}}
    if method == "patch":
        kwargs["json"] = {"approval_status": "approved"}
    r = getattr(client, method)(path, **kwargs)
    assert r.status_code == 401, r.text
    assert r.json()["detail"] == "Wrong username or password / తప్పు వివరాలు"
    # nothing changed
    assert client.get("/api/workers/1").status_code == 200


def test_admin_check(client):
    r = client.post("/api/admin/check", headers=H)
    assert r.status_code == 200
    assert r.json() == {"ok": True, "username": "admin"}


def test_admin_password_stored_hashed(client):
    with closing(database.get_conn()) as conn:
        row = conn.execute("SELECT password_hash FROM admins WHERE username='admin'").fetchone()
    assert "admin123" not in row["password_hash"]
    assert row["password_hash"].startswith("pbkdf2_sha256$")


# ---------- list ----------

def test_admin_list_all_statuses_pending_first(client):
    r = client.get("/api/admin/workers", headers=H)
    assert r.status_code == 200
    ws = r.json()
    statuses = [w["approval_status"] for w in ws]
    assert "pending" in statuses and "approved" in statuses
    first_non_pending = next(i for i, s in enumerate(statuses) if s != "pending")
    assert all(s != "pending" for s in statuses[first_non_pending:])


def test_admin_list_newest_first_within_status(client):
    a = register(client).json()
    b = register(client).json()
    ids = [w["id"] for w in client.get("/api/admin/workers", params={"status": "pending"}, headers=H).json()]
    assert ids.index(b["id"]) < ids.index(a["id"])


@pytest.mark.parametrize("status", ["pending", "approved", "rejected"])
def test_admin_list_status_filter(client, status):
    w = register(client).json()
    patch(client, w["id"], {"approval_status": "rejected"})
    ws = client.get("/api/admin/workers", params={"status": status}, headers=H).json()
    assert ws and all(x["approval_status"] == status for x in ws)


def test_admin_list_bad_status(client):
    r = client.get("/api/admin/workers", params={"status": "bogus"}, headers=H)
    assert r.status_code in (400, 422)


# ---------- approve / reject ----------

def test_approve_makes_visible(client):
    w = register(client, village="Adminpur").json()
    r = patch(client, w["id"], {"approval_status": "approved"})
    assert r.status_code == 200 and r.json()["approval_status"] == "approved"
    assert client.get(f"/api/workers/{w['id']}").status_code == 200
    assert "Adminpur" in client.get("/api/villages").json()


def test_reject(client):
    w = register(client).json()
    r = patch(client, w["id"], {"approval_status": "rejected"})
    assert r.status_code == 200 and r.json()["approval_status"] == "rejected"
    assert client.get(f"/api/workers/{w['id']}").status_code == 404


def test_bad_status_400(client):
    w = register(client).json()
    r = patch(client, w["id"], {"approval_status": "maybe"})
    assert r.status_code == 400 and " / " in r.json()["detail"]


def test_patch_missing_worker_404(client):
    r = patch(client, 999999, {"name": "Someone"})
    assert r.status_code == 404 and " / " in r.json()["detail"]


# ---------- edit ----------

def test_edit_fields(client):
    w = register(client).json()
    r = patch(client, w["id"], {
        "name": "  New   Name ", "phone": "+91 70000 11111", "category_slug": "plumber",
        "village": " guntur  town ", "experience_years": 12,
    })
    assert r.status_code == 200, r.text
    got = r.json()
    assert got["name"] == "New Name" and got["phone"] == "7000011111"
    assert got["category_slug"] == "plumber" and got["category_name_en"] == "Plumber"
    assert got["village"] == "Guntur Town" and got["experience_years"] == 12
    assert got["approval_status"] == "pending"  # untouched


def test_edit_partial_keeps_other_fields(client):
    w = register(client, experience_years="7").json()
    got = patch(client, w["id"], {"name": "Only Name"}).json()
    assert got["experience_years"] == 7 and got["phone"] == w["phone"] and got["village"] == w["village"]


def test_edit_experience_null_and_empty(client):
    w = register(client, experience_years="7").json()
    assert patch(client, w["id"], {"experience_years": None}).json()["experience_years"] is None
    patch(client, w["id"], {"experience_years": 3})
    assert patch(client, w["id"], {"experience_years": ""}).json()["experience_years"] is None
    assert patch(client, w["id"], {"experience_years": "9"}).json()["experience_years"] == 9


@pytest.mark.parametrize("body", [
    {"name": "A"}, {"name": ""}, {"phone": "12345"}, {"phone": "5876543210"}, {"category_slug": "nope"},
    {"village": "x"}, {"experience_years": 61}, {"experience_years": -1}, {"experience_years": "abc"},
])
def test_edit_validation(client, body):
    w = register(client).json()
    r = patch(client, w["id"], body)
    assert r.status_code == 400, r.text
    assert " / " in r.json()["detail"]
    # no partial change
    assert client.get("/api/admin/workers", headers=H).status_code == 200


def test_edit_validation_is_atomic(client):
    w = register(client, name="Original Name").json()
    r = patch(client, w["id"], {"name": "Changed Name", "phone": "bad"})
    assert r.status_code == 400
    ws = {x["id"]: x for x in client.get("/api/admin/workers", headers=H).json()}
    assert ws[w["id"]]["name"] == "Original Name"


def test_edit_duplicate_phone_409(client):
    w = register(client).json()
    r = patch(client, w["id"], {"phone": "9000000001"})
    assert r.status_code == 409
    assert "already registered" in r.json()["detail"]


def test_edit_same_phone_is_ok(client):
    w = register(client).json()
    r = patch(client, w["id"], {"phone": w["phone"]})
    assert r.status_code == 200


def test_empty_patch_returns_worker(client):
    w = register(client).json()
    r = patch(client, w["id"], {})
    assert r.status_code == 200 and r.json()["id"] == w["id"]


# ---------- delete worker ----------

def test_delete_worker_removes_photo_and_reviews(client):
    w = register(client, files={"photo": ("me.jpg", JPG_BYTES, "image/jpeg")}).json()
    patch(client, w["id"], {"approval_status": "approved"})
    fname = w["photo_url"].rsplit("/", 1)[1]
    photo = os.path.join(UPLOAD_DIR, fname)
    assert os.path.exists(photo)
    for i in range(2):
        assert client.post(f"/api/workers/{w['id']}/reviews",
                           json={"rating": 4, "device_id": f"device-del-{i}"}).status_code == 201

    r = client.delete(f"/api/admin/workers/{w['id']}", headers=H)
    assert r.status_code == 204 and r.content == b""
    assert not os.path.exists(photo)
    assert client.get(f"/api/workers/{w['id']}").status_code == 404
    with closing(database.get_conn()) as conn:
        n = conn.execute("SELECT COUNT(*) FROM reviews WHERE worker_id = ?", (w["id"],)).fetchone()[0]
    assert n == 0
    assert all(rv["worker_id"] != w["id"] for rv in client.get("/api/admin/reviews", headers=H).json())
    assert client.get(w["photo_url"]).status_code == 404


def test_delete_missing_worker_404(client):
    assert client.delete("/api/admin/workers/999999", headers=H).status_code == 404


# ---------- reviews ----------

def test_admin_reviews_list_and_delete(client):
    w = make_approved(client, name="Review Target")
    rv = client.post(f"/api/workers/{w['id']}/reviews",
                     json={"rating": 1, "comment": "bad", "device_id": "device-adm-1"}).json()
    lst = client.get("/api/admin/reviews", headers=H).json()
    assert lst[0]["id"] == rv["id"]  # newest first
    assert set(lst[0]) == {"id", "worker_id", "worker_name", "rating", "comment", "customer_name", "created_at"}
    assert lst[0]["worker_name"] == "Review Target"

    assert client.delete(f"/api/admin/reviews/{rv['id']}", headers=H).status_code == 204
    assert client.get(f"/api/workers/{w['id']}/reviews").json() == []
    got = client.get(f"/api/workers/{w['id']}").json()
    assert got["review_count"] == 0 and got["avg_rating"] == 0
    assert client.delete(f"/api/admin/reviews/{rv['id']}", headers=H).status_code == 404
    # same device can now review again
    assert client.post(f"/api/workers/{w['id']}/reviews",
                       json={"rating": 5, "device_id": "device-adm-1"}).status_code == 201


def test_custom_admin_env(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "custom.db"))
    monkeypatch.setenv("MANA_ADMIN_USERNAME", "boss")
    monkeypatch.setenv("MANA_ADMIN_PASSWORD", "s3cret!")
    with TestClient(app) as c:
        assert c.post("/api/admin/check", headers=basic("boss", "s3cret!")).status_code == 200
        assert c.post("/api/admin/check", headers=H).status_code == 401

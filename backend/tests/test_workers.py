import os

import pytest

from conftest import JPG_BYTES, PNG_BYTES, approve, make_approved, register


def public_ids(client, **params):
    r = client.get("/api/workers", params=params)
    assert r.status_code == 200
    return [w["id"] for w in r.json()]


# ---------- registration ----------

def test_register_success_is_pending_and_hidden(client):
    r = register(client, name="  Hari   Babu ", village="  new   village ")
    assert r.status_code == 201, r.text
    w = r.json()
    assert w["approval_status"] == "pending"
    assert w["name"] == "Hari Babu"
    assert w["village"] == "New Village"
    assert w["experience_years"] == 5
    assert w["avg_rating"] == 0 and w["review_count"] == 0
    assert w["photo_url"] is None
    assert w["category_name_te"] == "ఎలక్ట్రీషియన్"
    assert w["id"] not in public_ids(client)
    assert client.get(f"/api/workers/{w['id']}").status_code == 404
    assert "New Village" not in client.get("/api/villages").json()


def test_register_then_approve_becomes_visible(client):
    w = register(client, village="Approvepur").json()
    before = {c["slug"]: c["worker_count"] for c in client.get("/api/categories").json()}
    approve(client, w["id"])
    assert w["id"] in public_ids(client)
    assert client.get(f"/api/workers/{w['id']}").status_code == 200
    assert "Approvepur" in client.get("/api/villages").json()
    after = {c["slug"]: c["worker_count"] for c in client.get("/api/categories").json()}
    assert after["electrician"] == before["electrician"] + 1


def test_register_experience_empty_is_null(client):
    r = register(client, experience_years="")
    assert r.status_code == 201
    assert r.json()["experience_years"] is None


def test_register_experience_missing_is_null(client):
    r = register(client, experience_years=None)
    assert r.status_code == 201
    assert r.json()["experience_years"] is None


@pytest.mark.parametrize("bad", ["-1", "61", "abc", "2.5"])
def test_register_bad_experience(client, bad):
    r = register(client, experience_years=bad)
    assert r.status_code == 400
    assert " / " in r.json()["detail"]


@pytest.mark.parametrize("bad", ["", "A", "x" * 61, "   "])
def test_register_bad_name(client, bad):
    r = register(client, name=bad)
    assert r.status_code == 400
    assert " / " in r.json()["detail"]


@pytest.mark.parametrize("bad", ["", "a", "y" * 61])
def test_register_bad_village(client, bad):
    r = register(client, village=bad)
    assert r.status_code == 400
    assert " / " in r.json()["detail"]


@pytest.mark.parametrize("bad", ["", "no-such-service"])
def test_register_bad_category(client, bad):
    r = register(client, category_slug=bad)
    assert r.status_code == 400
    assert " / " in r.json()["detail"]


def test_register_missing_fields_friendly_400(client):
    r = client.post("/api/workers", data={})
    assert r.status_code == 400
    assert " / " in r.json()["detail"]


@pytest.mark.parametrize("ext,data,ctype", [("jpg", JPG_BYTES, "image/jpeg"), ("png", PNG_BYTES, "image/png")])
def test_register_photo_ok_and_served(client, ext, data, ctype):
    r = register(client, files={"photo": (f"me.{ext}", data, ctype)})
    assert r.status_code == 201, r.text
    url = r.json()["photo_url"]
    assert url.startswith(f"/api/workers/{r.json()['id']}/photo?v=")
    got = client.get(url)
    assert got.status_code == 200 and got.content == data
    assert got.headers["content-type"] == ctype
    assert "immutable" in got.headers["cache-control"]


def test_photo_of_worker_without_photo_is_404(client):
    w = register(client).json()
    assert w["photo_url"] is None
    assert client.get(f"/api/workers/{w['id']}/photo").status_code == 404
    assert client.get("/api/workers/999999/photo").status_code == 404


def test_register_photo_bad_type(client):
    r = register(client, files={"photo": ("doc.txt", b"hello world, not an image", "text/plain")})
    assert r.status_code == 400
    assert " / " in r.json()["detail"]


def test_register_photo_fake_extension_rejected(client):
    r = register(client, files={"photo": ("evil.jpg", b"<script>alert(1)</script>", "image/jpeg")})
    assert r.status_code == 400


def test_register_photo_oversize(client):
    big = JPG_BYTES + b"\x00" * (2 * 1024 * 1024)
    r = register(client, files={"photo": ("big.jpg", big, "image/jpeg")})
    assert r.status_code == 400
    assert "2 MB" in r.json()["detail"]
    assert _photo_count() == 0


def test_register_empty_photo_part_ok(client):
    r = register(client, files={"photo": ("", b"", "application/octet-stream")})
    assert r.status_code == 201, r.text
    assert r.json()["photo_url"] is None


def test_register_bad_input_does_not_save_photo(client):
    r = register(client, phone="123", files={"photo": ("me.jpg", JPG_BYTES, "image/jpeg")})
    assert r.status_code == 400
    assert _photo_count() == 0


def test_duplicate_phone_does_not_save_photo(client):
    r = register(client, phone="9000000001", files={"photo": ("me.jpg", JPG_BYTES, "image/jpeg")})
    assert r.status_code == 409
    assert _photo_count() == 0


def _photo_count() -> int:
    from contextlib import closing

    from app.database import get_conn

    with closing(get_conn()) as conn:
        return int(conn.execute("SELECT COUNT(*) FROM worker_photos").fetchone()[0])


# ---------- phone validation ----------

@pytest.mark.parametrize("raw,expected", [
    ("9876543210", "9876543210"),
    ("98765 43210", "9876543210"),
    ("+91 98765 43210", "9876543210"),
    ("+919876543210", "9876543210"),
    ("987-654-3210", "9876543210"),
    ("+91-98765-43210", "9876543210"),
    ("6123456789", "6123456789"),
])
def test_phone_valid_forms(client, raw, expected):
    r = register(client, phone=raw)
    assert r.status_code == 201, r.text
    assert r.json()["phone"] == expected


@pytest.mark.parametrize("raw", [
    "987654321", "5876543210", "98765abcde", "abcdefghij", "98765432101", "+92 9876543210", "0000000000",
])
def test_phone_invalid(client, raw):
    r = register(client, phone=raw)
    assert r.status_code == 400
    assert " / " in r.json()["detail"]


def test_duplicate_phone_409(client):
    assert register(client, phone="9123456780").status_code == 201
    r = register(client, phone="+91 91234 56780")
    assert r.status_code == 409
    assert "already registered" in r.json()["detail"] and " / " in r.json()["detail"]


def test_duplicate_of_seed_phone_409(client):
    assert register(client, phone="9000000001").status_code == 409


# ---------- listing / filters / search ----------

def test_list_only_approved(client):
    ws = client.get("/api/workers").json()
    assert ws and all(w["approval_status"] == "approved" for w in ws)
    phones = {w["phone"] for w in ws}
    assert "9000000021" not in phones and "9000000022" not in phones


def test_category_filter(client):
    ws = client.get("/api/workers", params={"category": "electrician"}).json()
    assert ws and all(w["category_slug"] == "electrician" for w in ws)
    assert client.get("/api/workers", params={"category": "nope"}).json() == []


def test_village_filter_case_insensitive_exact(client):
    a = client.get("/api/workers", params={"village": "tenali"}).json()
    b = client.get("/api/workers", params={"village": "TENALI"}).json()
    assert a and [w["id"] for w in a] == [w["id"] for w in b]
    assert all(w["village"] == "Tenali" for w in a)
    assert client.get("/api/workers", params={"village": "Ten"}).json() == []


def test_category_and_village_combined(client):
    ws = client.get("/api/workers", params={"category": "plumber", "village": "tenali"}).json()
    assert ws and all(w["category_slug"] == "plumber" and w["village"] == "Tenali" for w in ws)


def test_search_by_name(client):
    w = make_approved(client, name="Zebulon Unique")
    assert w["id"] in public_ids(client, q="zebulon")
    assert w["id"] in public_ids(client, q="UNIQUE")


def test_search_by_village(client):
    w = make_approved(client, village="Qwertyville")
    assert w["id"] in public_ids(client, q="qwerty")


def test_search_by_category_english(client):
    ws = client.get("/api/workers", params={"q": "PLUMB"}).json()
    assert ws and all(w["category_slug"] == "plumber" for w in ws)


def test_search_by_category_telugu(client):
    ws = client.get("/api/workers", params={"q": "ప్లంబర్"}).json()
    assert ws and all(w["category_slug"] == "plumber" for w in ws)


def test_search_no_match_and_wildcards(client):
    assert client.get("/api/workers", params={"q": "zzzznotfound"}).json() == []
    assert client.get("/api/workers", params={"q": "%"}).json() == []
    assert client.get("/api/workers", params={"q": "_"}).json() == []


def test_search_does_not_reveal_pending(client):
    register(client, name="Hiddenperson")
    assert client.get("/api/workers", params={"q": "hiddenperson"}).json() == []


def test_list_order_by_rating(client):
    ws = client.get("/api/workers").json()
    keys = [(-w["avg_rating"], -w["review_count"]) for w in ws]
    assert keys == sorted(keys)


# ---------- details ----------

def test_worker_details_200(client):
    wid = client.get("/api/workers").json()[0]["id"]
    r = client.get(f"/api/workers/{wid}")
    assert r.status_code == 200
    expected_keys = {"id", "name", "phone", "category_slug", "category_name_en", "category_name_te",
                     "category_icon", "village", "experience_years", "photo_url", "avg_rating",
                     "review_count", "approval_status", "created_at"}
    assert set(r.json()) == expected_keys


def test_worker_details_404(client):
    r = client.get("/api/workers/999999")
    assert r.status_code == 404
    assert " / " in r.json()["detail"]


def test_rejected_worker_404(client):
    w = register(client).json()
    approve(client, w["id"], "rejected")
    assert client.get(f"/api/workers/{w['id']}").status_code == 404
    assert w["id"] not in public_ids(client)


def test_unapproving_hides_again(client):
    w = make_approved(client)
    approve(client, w["id"], "pending")
    assert client.get(f"/api/workers/{w['id']}").status_code == 404

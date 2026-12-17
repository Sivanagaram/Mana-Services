"""Edge cases found while preparing the app for real users."""
from conftest import ADMIN, ADMIN_HEADERS, basic, make_approved, register

HUGE_ID = "99999999999999999999"


def test_huge_ids_do_not_crash(client):
    for method, path in [
        ("get", f"/api/workers/{HUGE_ID}"),
        ("get", f"/api/workers/{HUGE_ID}/reviews"),
        ("get", "/api/workers/0"),
        ("get", "/api/workers/-5"),
    ]:
        r = getattr(client, method)(path)
        assert r.status_code in (404, 422), (path, r.status_code, r.text)
    r = client.post(f"/api/workers/{HUGE_ID}/reviews", json={"rating": 5, "device_id": "device-12345"})
    assert r.status_code in (404, 422)
    for method, path in [
        ("patch", f"/api/admin/workers/{HUGE_ID}"),
        ("delete", f"/api/admin/workers/{HUGE_ID}"),
        ("delete", f"/api/admin/reviews/{HUGE_ID}"),
    ]:
        kwargs = {"json": {}} if method == "patch" else {}
        r = getattr(client, method)(path, headers=ADMIN_HEADERS, **kwargs)
        assert r.status_code in (404, 422), (path, r.status_code)


def test_name_and_village_need_a_letter(client):
    assert register(client, name="12345").status_code == 400
    assert register(client, name="..").status_code == 400
    assert register(client, village="123").status_code == 400
    assert register(client, village="--").status_code == 400
    # Telugu names and villages are fine.
    r = register(client, name="రమేష్", village="తెనాలి")
    assert r.status_code == 201, r.text
    assert r.json()["name"] == "రమేష్"


def test_invisible_characters_are_removed(client):
    r = register(client, name="Ra​mu\x00 \t Babu", village="  ten\x07ali  ")
    assert r.status_code == 201, r.text
    assert r.json()["name"] == "Ramu Babu"
    assert r.json()["village"] == "Tenali"


def test_search_with_many_words(client):
    make_approved(client, name="Venkat", category_slug="plumber", village="Zedpur")
    make_approved(client, name="Gopal", category_slug="plumber", village="Yedpur")
    make_approved(client, name="Hari", category_slug="electrician", village="Zedpur")
    names = {w["name"] for w in client.get("/api/workers", params={"q": "plumber zedpur"}).json()}
    assert names == {"Venkat"}
    names = {w["name"] for w in client.get("/api/workers", params={"q": "  ZEDPUR  "}).json()}
    assert names == {"Venkat", "Hari"}
    assert client.get("/api/workers", params={"q": "x" * 5000}).status_code == 200


def test_review_comment_keeps_lines_but_not_junk(client):
    w = make_approved(client)
    r = client.post(
        f"/api/workers/{w['id']}/reviews",
        json={"rating": 4, "comment": "Good\n\n\n\nwork\x00 done", "customer_name": " Sita​ ", "device_id": "device-abcdef"},
    )
    assert r.status_code == 201, r.text
    assert r.json()["comment"] == "Good\n\nwork done"
    assert r.json()["customer_name"] == "Sita"


def test_login_is_locked_after_many_wrong_tries(client):
    wrong = basic("admin", "not-the-password")
    for _ in range(10):
        assert client.post("/api/admin/check", headers=wrong).status_code == 401
    r = client.post("/api/admin/check", headers=wrong)
    assert r.status_code == 429
    assert "15" in r.json()["detail"]
    # Even the right password waits while locked.
    assert client.post("/api/admin/check", headers=ADMIN_HEADERS).status_code == 429


def test_right_login_clears_wrong_tries(client):
    wrong = basic("admin", "nope-nope")
    for _ in range(9):
        client.post("/api/admin/check", headers=wrong)
    assert client.post("/api/admin/check", headers=ADMIN_HEADERS).status_code == 200
    for _ in range(9):
        assert client.post("/api/admin/check", headers=wrong).status_code == 401


def test_wrong_login_has_no_browser_popup_header(client):
    r = client.post("/api/admin/check", headers=basic("admin", "bad-password"))
    assert r.status_code == 401
    assert "www-authenticate" not in {k.lower() for k in r.headers}


def test_change_password(client):
    url = "/api/admin/password"
    r = client.post(url, json={"current_password": "wrong", "new_password": "newpass123"}, headers=ADMIN_HEADERS)
    assert r.status_code == 400
    r = client.post(url, json={"current_password": ADMIN[1], "new_password": "short"}, headers=ADMIN_HEADERS)
    assert r.status_code == 400
    r = client.post(url, json={"current_password": ADMIN[1], "new_password": " spaces123 "}, headers=ADMIN_HEADERS)
    assert r.status_code == 400
    r = client.post(url, json={"current_password": ADMIN[1], "new_password": "newpass123"}, headers=ADMIN_HEADERS)
    assert r.status_code == 200, r.text
    assert client.post("/api/admin/check", headers=ADMIN_HEADERS).status_code == 401
    assert client.post("/api/admin/check", headers=basic("admin", "newpass123")).status_code == 200


def test_change_password_needs_login(client):
    r = client.post("/api/admin/password", json={"current_password": "a", "new_password": "newpass123"})
    assert r.status_code == 401


def test_app_stops_saving_when_free_limit_is_near(client, monkeypatch):
    """COST RULE: past the safety limit, new data is refused (507) instead of growing the bill."""
    from app import database

    w = make_approved(client)
    monkeypatch.setattr(database, "MAX_DB_MB", 0)
    database.reset_size_cache()
    r = register(client)
    assert r.status_code == 507 and " / " in r.json()["detail"]
    r = client.post(f"/api/workers/{w['id']}/reviews", json={"rating": 5, "device_id": "device-full-1"})
    assert r.status_code == 507
    # Reading and admin clean-up still work while full.
    assert client.get("/api/workers").status_code == 200
    assert client.delete(f"/api/admin/workers/{w['id']}", headers=ADMIN_HEADERS).status_code == 204

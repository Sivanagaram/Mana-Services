import pytest

from conftest import ADMIN_HEADERS, make_approved, register


def post_review(client, wid, rating=5, device="device-0001", **kw):
    body = {"rating": rating, "device_id": device, **kw}
    return client.post(f"/api/workers/{wid}/reviews", json=body)


@pytest.mark.parametrize("rating", [1, 2, 3, 4, 5])
def test_valid_ratings(client, rating):
    w = make_approved(client)
    r = post_review(client, w["id"], rating, comment="ok", customer_name="Sita")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["rating"] == rating and body["comment"] == "ok" and body["customer_name"] == "Sita"
    assert set(body) == {"id", "rating", "comment", "customer_name", "created_at"}


@pytest.mark.parametrize("rating", [0, 6, -1, "x", None, 3.5, True, ""])
def test_bad_ratings_400(client, rating):
    w = make_approved(client)
    r = post_review(client, w["id"], rating)
    assert r.status_code == 400, r.text
    assert " / " in r.json()["detail"]


def test_missing_rating_400(client):
    w = make_approved(client)
    r = client.post(f"/api/workers/{w['id']}/reviews", json={"device_id": "device-0001"})
    assert r.status_code == 400


def test_duplicate_device_409(client):
    w = make_approved(client)
    assert post_review(client, w["id"], 5).status_code == 201
    r = post_review(client, w["id"], 1)
    assert r.status_code == 409
    assert "already rated" in r.json()["detail"] and " / " in r.json()["detail"]
    assert post_review(client, w["id"], 3, device="device-0002").status_code == 201
    w2 = make_approved(client)
    assert post_review(client, w2["id"], 3).status_code == 201


def test_device_id_never_returned(client):
    w = make_approved(client)
    r = post_review(client, w["id"], 4, device="secret-device-xyz")
    assert "device_id" not in r.json() and "secret-device-xyz" not in r.text
    lst = client.get(f"/api/workers/{w['id']}/reviews")
    assert "secret-device-xyz" not in lst.text
    assert all("device_id" not in rv for rv in lst.json())
    adm = client.get("/api/admin/reviews", headers=ADMIN_HEADERS)
    assert "secret-device-xyz" not in adm.text


def test_avg_and_count_update(client):
    w = make_approved(client)
    for i, rating in enumerate([5, 4, 4]):
        assert post_review(client, w["id"], rating, device=f"device-avg-{i}").status_code == 201
    got = client.get(f"/api/workers/{w['id']}").json()
    assert got["review_count"] == 3
    assert got["avg_rating"] == 4.3
    listed = [x for x in client.get("/api/workers").json() if x["id"] == w["id"]][0]
    assert listed["avg_rating"] == 4.3 and listed["review_count"] == 3


def test_reviews_newest_first(client):
    w = make_approved(client)
    ids = [post_review(client, w["id"], 3, device=f"device-ord-{i}").json()["id"] for i in range(3)]
    got = [r["id"] for r in client.get(f"/api/workers/{w['id']}/reviews").json()]
    assert got == list(reversed(ids))


def test_reviews_blocked_for_pending_and_rejected(client):
    w = register(client).json()
    assert post_review(client, w["id"]).status_code == 404
    assert client.get(f"/api/workers/{w['id']}/reviews").status_code == 404
    client.patch(f"/api/admin/workers/{w['id']}", json={"approval_status": "rejected"}, headers=ADMIN_HEADERS)
    assert post_review(client, w["id"]).status_code == 404


def test_reviews_missing_worker_404(client):
    r = post_review(client, 999999)
    assert r.status_code == 404 and " / " in r.json()["detail"]
    assert client.get("/api/workers/999999/reviews").status_code == 404


def test_comment_and_name_limits(client):
    w = make_approved(client)
    assert post_review(client, w["id"], 5, device="device-lim-1", comment="c" * 301).status_code == 400
    assert post_review(client, w["id"], 5, device="device-lim-2", customer_name="n" * 41).status_code == 400
    assert post_review(client, w["id"], 5, device="device-lim-3", comment="c" * 300,
                       customer_name="n" * 40).status_code == 201


def test_telugu_comment_roundtrip(client):
    w = make_approved(client)
    r = post_review(client, w["id"], 5, comment="చాలా బాగా చేశారు", customer_name="లక్ష్మి")
    assert r.status_code == 201
    got = client.get(f"/api/workers/{w['id']}/reviews").json()[0]
    assert got["comment"] == "చాలా బాగా చేశారు" and got["customer_name"] == "లక్ష్మి"


@pytest.mark.parametrize("device", ["short", "d" * 65])
def test_bad_device_id_rejected(client, device):
    w = make_approved(client)
    assert post_review(client, w["id"], 5, device=device).status_code in (400, 422)


def test_avg_rating_not_writable_via_patch(client):
    w = make_approved(client)
    post_review(client, w["id"], 2)
    r = client.patch(f"/api/admin/workers/{w['id']}",
                     json={"avg_rating": 5.0, "review_count": 100}, headers=ADMIN_HEADERS)
    assert r.status_code in (200, 400, 422)
    got = client.get(f"/api/workers/{w['id']}").json()
    assert got["avg_rating"] == 2.0 and got["review_count"] == 1


def test_avg_rating_and_status_in_registration_ignored(client):
    r = register(client, avg_rating="5", review_count="99", approval_status="approved")
    assert r.status_code == 201
    assert r.json()["avg_rating"] == 0 and r.json()["review_count"] == 0
    assert r.json()["approval_status"] == "pending"

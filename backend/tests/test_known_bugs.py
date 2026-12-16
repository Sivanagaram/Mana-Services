"""Regression tests for bugs found during QA (now fixed)."""


from conftest import make_approved, register


# Regression test for fixed BUG-1
def test_blank_device_id_rejected(client):
    w = make_approved(client)
    r = client.post(f"/api/workers/{w['id']}/reviews", json={"rating": 4, "device_id": " " * 10})
    assert r.status_code in (400, 422)


# Regression test for fixed BUG-2 (Telugu / other-script digits must become 0-9)
def test_phone_non_ascii_digits_not_stored(client):
    r = register(client, phone="98" + "౧" * 8)  # Telugu digit one
    # Either converted to ASCII digits, or rejected with the friendly 400 - never stored as-is.
    assert r.status_code == 400 or (r.status_code == 201 and r.json()["phone"] == "9811111111")

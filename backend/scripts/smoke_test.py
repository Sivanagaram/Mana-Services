"""Check a running Mana Services API (local or online) end to end. Uses only the Python standard library.

Usage (from the backend folder):
    venv\\Scripts\\python.exe scripts\\smoke_test.py https://your-api.vercel.app
    venv\\Scripts\\python.exe scripts\\smoke_test.py https://your-api.vercel.app --admin-user siva --admin-pass "..."

Without admin details it only reads data and registers one test worker (left "waiting" — delete it in Admin).
With admin details it also approves the test worker, rates it, checks it is visible, then deletes it again.
Exit code 0 = all good, 1 = something failed.
"""
import argparse
import base64
import json
import secrets
import sys
import urllib.error
import urllib.request

# Smallest valid JPEG header the server accepts as an image.
TINY_JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64


class Api:
    def __init__(self, base: str, auth: tuple[str, str] | None):
        self.base = base.rstrip("/")
        self.auth = auth

    def call(self, method: str, path: str, *, body: bytes | None = None, ctype: str | None = None,
             admin: bool = False) -> tuple[int, bytes, dict]:
        req = urllib.request.Request(self.base + path, data=body, method=method)
        if ctype:
            req.add_header("Content-Type", ctype)
        if admin and self.auth:
            token = base64.b64encode(f"{self.auth[0]}:{self.auth[1]}".encode()).decode()
            req.add_header("Authorization", f"Basic {token}")
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                return res.status, res.read(), dict(res.headers)
        except urllib.error.HTTPError as err:
            return err.code, err.read(), dict(err.headers)

    def json(self, method: str, path: str, payload: dict | None = None, admin: bool = False) -> tuple[int, object]:
        body = json.dumps(payload).encode() if payload is not None else None
        status, raw, _ = self.call(method, path, body=body, ctype="application/json" if body else None, admin=admin)
        try:
            return status, json.loads(raw or b"null")
        except ValueError:
            return status, raw[:200]


def multipart(fields: dict[str, str], photo: bytes) -> tuple[bytes, str]:
    boundary = "mana" + secrets.token_hex(8)
    parts = []
    for name, value in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="photo"; filename="test.jpg"\r\n'
        f"Content-Type: image/jpeg\r\n\r\n".encode() + photo + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke test for the Mana Services API")
    parser.add_argument("base_url")
    parser.add_argument("--admin-user")
    parser.add_argument("--admin-pass")
    args = parser.parse_args()
    auth = (args.admin_user, args.admin_pass) if args.admin_user and args.admin_pass else None
    api = Api(args.base_url, auth)
    failures = 0

    def check(label: str, ok: bool, detail: object = "") -> bool:
        nonlocal failures
        print(("PASS  " if ok else "FAIL  ") + label + ("" if ok else f"   -> {detail}"))
        failures += 0 if ok else 1
        return ok

    status, health = api.json("GET", "/api/health")
    check("health", status == 200 and isinstance(health, dict) and health.get("status") == "ok", (status, health))
    if isinstance(health, dict):
        print(f"      database: {health.get('database')}")
    status, cats = api.json("GET", "/api/categories")
    check("categories (11)", status == 200 and isinstance(cats, list) and len(cats) == 11, (status, cats))
    status, villages = api.json("GET", "/api/villages")
    check("villages list", status == 200 and isinstance(villages, list), (status, villages))
    status, workers = api.json("GET", "/api/workers")
    check("workers list", status == 200 and isinstance(workers, list), (status, workers))

    # A test worker with a random valid phone number (starts with 6, very unlikely to be real).
    phone = "6" + "".join(secrets.choice("0123456789") for _ in range(9))
    body, ctype = multipart(
        {"name": "Smoke Test", "phone": phone, "category_slug": "other", "village": "Testpur", "experience_years": "1"},
        TINY_JPEG,
    )
    status, raw, _ = api.call("POST", "/api/workers", body=body, ctype=ctype)
    worker = json.loads(raw) if status == 201 else {}
    if not check("register test worker", status == 201, (status, raw[:200])):
        return 1
    wid = worker["id"]
    check("new worker is waiting (hidden)", api.json("GET", f"/api/workers/{wid}")[0] == 404)
    if worker.get("photo_url"):
        status, raw, headers = api.call("GET", worker["photo_url"])
        check("photo saved and served", status == 200 and raw == TINY_JPEG, status)
    else:
        check("photo saved and served", False, "no photo_url")

    if not auth:
        print(f"\nNo admin details given: test worker #{wid} is left in 'Waiting'. Delete it in Admin.")
        return 1 if failures else 0

    check("admin login", api.json("POST", "/api/admin/check", admin=True)[0] == 200)
    status, _ = api.json("PATCH", f"/api/admin/workers/{wid}", {"approval_status": "approved"}, admin=True)
    check("approve", status == 200, status)
    check("visible after approve", api.json("GET", f"/api/workers/{wid}")[0] == 200)
    status, _ = api.json("POST", f"/api/workers/{wid}/reviews",
                         {"rating": 5, "comment": "smoke test", "device_id": "smoke-" + secrets.token_hex(6)})
    check("review saved", status == 201, status)
    status, w = api.json("GET", f"/api/workers/{wid}")
    check("rating counted", status == 200 and isinstance(w, dict) and w.get("review_count") == 1, w)
    status, _ = api.json("DELETE", f"/api/admin/workers/{wid}", admin=True)
    check("delete test worker", status == 204, status)
    check("gone after delete", api.json("GET", f"/api/workers/{wid}")[0] == 404)

    print("\nALL GOOD" if not failures else f"\n{failures} CHECK(S) FAILED")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

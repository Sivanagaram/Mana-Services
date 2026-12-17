from conftest import register

EXPECTED_TE = {
    "electrician": "ఎలక్ట్రీషియన్", "plumber": "ప్లంబర్", "carpenter": "వడ్రంగి", "barber": "బార్బర్",
    "painter": "పెయింటర్", "mechanic": "మెకానిక్", "house-cleaning": "ఇంటి శుభ్రత", "ac-repair": "ఏసీ రిపేర్",
    "washing-machine-repair": "వాషింగ్ మెషిన్ రిపేర్", "ro-repair": "ఆర్ఓ వాటర్ ఫిల్టర్ రిపేర్",
    "other": "ఇతర సేవలు",
}


def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"


def test_categories_eleven_with_telugu(client):
    r = client.get("/api/categories")
    assert r.status_code == 200
    cats = r.json()
    assert [c["slug"] for c in cats] == list(EXPECTED_TE)
    for c in cats:
        assert set(c) == {"slug", "name_en", "name_te", "icon", "worker_count"}
        assert c["name_te"] == EXPECTED_TE[c["slug"]]
        assert c["icon"]


def test_category_counts_approved_only(client):
    counts = {c["slug"]: c["worker_count"] for c in client.get("/api/categories").json()}
    public = client.get("/api/workers").json()
    for slug, n in counts.items():
        assert n == sum(1 for w in public if w["category_slug"] == slug)
    register(client, category_slug="barber")  # pending
    counts2 = {c["slug"]: c["worker_count"] for c in client.get("/api/categories").json()}
    assert counts2 == counts


def test_villages_sorted_distinct_approved(client):
    v = client.get("/api/villages").json()
    assert v == sorted(set(v))
    assert set(v) == {"Tenali", "Mangalagiri", "Ponnur", "Bapatla", "Guntur"}


def test_seed_data_shape(client):
    from app import database
    from contextlib import closing
    with closing(database.get_conn()) as conn:
        statuses = dict(conn.execute(
            "SELECT approval_status, COUNT(*) FROM workers GROUP BY approval_status").fetchall())
        n_reviews = conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
        fk = 1 if database.IS_POSTGRES else conn.execute("PRAGMA foreign_keys").fetchone()[0]  # Postgres always enforces
    assert statuses.get("approved", 0) >= 15 and statuses.get("pending", 0) >= 2
    assert n_reviews >= 20
    assert fk == 1


def test_init_db_idempotent(client):
    from app import database
    n1 = len(client.get("/api/workers").json())
    database.init_db()
    database.init_db()
    assert len(client.get("/api/workers").json()) == n1
    assert len(client.get("/api/categories").json()) == 11


def test_password_hash_format():
    from app.database import hash_password, verify_password
    h = hash_password("secret")
    algo, iters, salt, digest = h.split("$")
    assert algo == "pbkdf2_sha256" and int(iters) == 200_000 and len(salt) == 32
    assert verify_password("secret", h) and not verify_password("Secret", h)
    assert not verify_password("secret", "garbage")


def test_swagger_docs_available(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_cors_header_for_vite_origin(client):
    r = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"

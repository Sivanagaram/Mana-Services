"""SQLite access layer for Mana Services (schema, connections, shared query helpers)."""

import hashlib
import hmac
import os
import secrets
import sqlite3
from contextlib import closing
from typing import Any

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DB_PATH: str = os.environ.get("MANA_DB_PATH") or os.path.join(BACKEND_DIR, "mana.db")
UPLOAD_DIR: str = os.environ.get("MANA_UPLOAD_DIR") or os.path.join(BACKEND_DIR, "uploads")

os.makedirs(UPLOAD_DIR, exist_ok=True)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS categories (
  slug        TEXT PRIMARY KEY,
  name_en     TEXT NOT NULL,
  name_te     TEXT NOT NULL,
  icon        TEXT NOT NULL,
  sort_order  INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS workers (
  id                INTEGER PRIMARY KEY AUTOINCREMENT,
  name              TEXT NOT NULL,
  phone             TEXT NOT NULL UNIQUE,
  category_slug     TEXT NOT NULL REFERENCES categories(slug),
  village           TEXT NOT NULL,
  experience_years  INTEGER,
  photo_path        TEXT,
  approval_status   TEXT NOT NULL DEFAULT 'pending'
                    CHECK (approval_status IN ('pending','approved','rejected')),
  created_at        TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS admins (
  id             INTEGER PRIMARY KEY AUTOINCREMENT,
  username       TEXT NOT NULL UNIQUE,
  password_hash  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_workers_cat_village ON workers(category_slug, village);

CREATE TABLE IF NOT EXISTS reviews (
  id             INTEGER PRIMARY KEY AUTOINCREMENT,
  worker_id      INTEGER NOT NULL REFERENCES workers(id) ON DELETE CASCADE,
  rating         INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
  comment        TEXT NOT NULL DEFAULT '',
  customer_name  TEXT NOT NULL DEFAULT '',
  device_id      TEXT NOT NULL,
  created_at     TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE (worker_id, device_id)
);
"""

# (slug, name_en, name_te, icon, sort_order)
CATEGORIES: list[tuple[str, str, str, str, int]] = [
    ("electrician", "Electrician", "ఎలక్ట్రీషియన్", "⚡", 1),
    ("plumber", "Plumber", "ప్లంబర్", "🚰", 2),
    ("carpenter", "Carpenter", "వడ్రంగి", "🪚", 3),
    ("barber", "Barber", "బార్బర్", "💈", 4),
    ("painter", "Painter", "పెయింటర్", "🎨", 5),
    ("mechanic", "Mechanic", "మెకానిక్", "🔧", 6),
    ("house-cleaning", "House Cleaning", "ఇంటి శుభ్రత", "🧹", 7),
    ("ac-repair", "AC Repair", "ఏసీ రిపేర్", "❄️", 8),
    ("washing-machine-repair", "Washing Machine Repair", "వాషింగ్ మెషిన్ రిపేర్", "🧺", 9),
    ("ro-repair", "RO Water Purifier Repair", "ఆర్ఓ వాటర్ ఫిల్టర్ రిపేర్", "💧", 10),
    ("other", "Other Services", "ఇతర సేవలు", "🛠️", 11),
]

# Callers append: " WHERE w.approval_status = 'approved' ... GROUP BY w.id ORDER BY ..."
WORKER_SELECT: str = (
    "SELECT w.*, c.name_en, c.name_te, c.icon, "
    "ROUND(COALESCE(AVG(r.rating), 0), 1) AS avg_rating, "
    "COUNT(r.id) AS review_count "
    "FROM workers w "
    "JOIN categories c ON c.slug = w.category_slug "
    "LEFT JOIN reviews r ON r.worker_id = w.id"
)


def get_conn() -> sqlite3.Connection:
    """Open a new connection. The caller must close it."""
    # timeout: wait (instead of failing) when another request is writing at the same moment.
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _migrate_old_workers(conn: sqlite3.Connection) -> None:
    """Old schema had workers.is_active. Dev data only, so drop and recreate."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(workers)")}
    if "is_active" in cols and "approval_status" not in cols:
        conn.execute("DROP TABLE IF EXISTS reviews")
        conn.execute("DROP TABLE IF EXISTS workers")
        conn.commit()


PBKDF2_ITERATIONS = 200_000


def hash_password(password: str) -> str:
    """Return 'pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>'."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Check a password against a hash_password() string (constant-time compare)."""
    try:
        algo, iterations, salt_hex, hash_hex = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(digest.hex(), hash_hex)


def ensure_default_admin(conn: sqlite3.Connection) -> None:
    """Create the default admin account if there are no admins yet."""
    if conn.execute("SELECT COUNT(*) FROM admins").fetchone()[0]:
        return
    username = os.environ.get("MANA_ADMIN_USERNAME") or "admin"
    password = os.environ.get("MANA_ADMIN_PASSWORD") or "admin123"
    conn.execute(
        "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
        (username, hash_password(password)),
    )
    conn.commit()


def init_db() -> None:
    """Create tables, upsert categories and add sample data. Safe to call many times."""
    from app.seed import seed_if_empty

    with closing(get_conn()) as conn:
        _migrate_old_workers(conn)
        conn.executescript(SCHEMA_SQL)
        conn.executemany(
            "INSERT INTO categories (slug, name_en, name_te, icon, sort_order) "
            "VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(slug) DO UPDATE SET name_en = excluded.name_en, "
            "name_te = excluded.name_te, icon = excluded.icon, "
            "sort_order = excluded.sort_order",
            CATEGORIES,
        )
        conn.commit()
        ensure_default_admin(conn)
        conn.commit()
        seed_if_empty(conn)
        conn.commit()


def row_to_worker(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a WORKER_SELECT row into the Worker JSON object."""
    photo_path = row["photo_path"]
    return {
        "id": row["id"],
        "name": row["name"],
        "phone": row["phone"],
        "category_slug": row["category_slug"],
        "category_name_en": row["name_en"],
        "category_name_te": row["name_te"],
        "category_icon": row["icon"],
        "village": row["village"],
        "experience_years": row["experience_years"],
        "photo_url": f"/uploads/{photo_path}" if photo_path else None,
        "avg_rating": float(row["avg_rating"] or 0),
        "review_count": int(row["review_count"] or 0),
        "approval_status": row["approval_status"],
        "created_at": row["created_at"],
    }


# Largest id SQLite can store; bigger numbers in a URL would crash the query.
MAX_ID = 2**63 - 1


def has_letter(text: str) -> bool:
    """True if the text has at least one real letter (English, Telugu, ...), not only digits/symbols."""
    return any(ch.isalpha() for ch in text)


def clean_text(text: str | None) -> str:
    """Remove invisible/control characters, trim and collapse inner spaces."""
    keep = ("‌", "‍")  # zero-width joiners used in Telugu spelling
    visible = "".join(ch for ch in (text or "") if ch.isprintable() or ch in keep)
    return " ".join(visible.split())


def normalize_village(text: str) -> str:
    """Strip, collapse inner spaces and Title Case: '  tenali  town ' -> 'Tenali Town'."""
    return clean_text(text).title()

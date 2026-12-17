"""Worker listing, details and registration (PLAN §5 "Workers")."""

import re
import secrets
from contextlib import closing
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Path, Response, UploadFile

from app.database import (
    MAX_ID,
    WORKER_SELECT,
    STORAGE_FULL_MESSAGE,
    IntegrityError,
    clean_text,
    get_conn,
    has_letter,
    like_contains,
    normalize_village,
    now_text,
    row_to_worker,
    storage_full,
)

router = APIRouter(tags=["Workers"])

# The app shrinks photos on the phone (about 100-300 KB), so 2 MB is plenty.
# Vercel refuses request bodies over 4.5 MB.
MAX_PHOTO_BYTES = 2 * 1024 * 1024

ORDER_BY = " ORDER BY avg_rating DESC, review_count DESC, LOWER(w.name), w.id"

# Friendly bilingual messages (English / Telugu).
MSG_NAME = "Please enter your name (2 to 60 letters) / దయచేసి మీ పేరు రాయండి (2 నుండి 60 అక్షరాలు)"
MSG_PHONE = (
    "Please enter a correct 10-digit mobile number / "
    "దయచేసి సరైన 10 అంకెల మొబైల్ నంబర్ రాయండి"
)
MSG_CATEGORY = "Please choose your service / దయచేసి మీ సేవను ఎంచుకోండి"
MSG_VILLAGE = (
    "Please enter your village or town name (2 to 60 letters) / "
    "దయచేసి మీ గ్రామం లేదా పట్టణం పేరు రాయండి (2 నుండి 60 అక్షరాలు)"
)
MSG_EXPERIENCE = (
    "Experience must be a number of years from 0 to 60 / "
    "అనుభవం 0 నుండి 60 సంవత్సరాల మధ్య సంఖ్యగా ఉండాలి"
)
MSG_PHOTO_TYPE = (
    "Photo must be a JPG, PNG or WEBP picture / "
    "ఫోటో JPG, PNG లేదా WEBP చిత్రంగా ఉండాలి"
)
MSG_PHOTO_SIZE = "Photo is too big. Please use a photo under 2 MB / ఫోటో చాలా పెద్దది. 2 MB లోపు ఫోటో వాడండి"
MSG_DUPLICATE = "This mobile number is already registered / ఈ మొబైల్ నంబర్ ఇప్పటికే నమోదు అయింది"
MSG_NOT_FOUND = "Worker not found / పనివారు కనబడలేదు"


def _bad(message: str) -> HTTPException:
    return HTTPException(status_code=400, detail=message)


def _clean(value: str | None) -> str:
    """Drop invisible characters, trim and collapse inner whitespace; None becomes ''."""
    return clean_text(value)


# ---------- field validation ----------

def validate_name(raw: str | None) -> str:
    name = _clean(raw)
    if not 2 <= len(name) <= 60 or not has_letter(name):
        raise _bad(MSG_NAME)
    return name


def normalize_phone(raw: str | None) -> str:
    """Accept spaces, dashes, brackets, dots and a +91 / 91 / 0 prefix; return 10 digits."""
    # Phones with a Telugu (or other) keyboard may type digits like ౯౮౭ — convert them to 0-9
    # so the stored number always works in a tel: link.
    text = "".join(str(int(ch)) if ch.isdecimal() else ch for ch in (raw or "").strip())
    if not text:
        raise _bad(MSG_PHONE)
    if not re.fullmatch(r"[0-9\s\-().+]+", text):
        raise _bad(MSG_PHONE)
    digits = re.sub(r"[^0-9]", "", text)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if not re.fullmatch(r"[6-9]\d{9}", digits):
        raise _bad(MSG_PHONE)
    return digits


def validate_category(conn: Any, raw: str | None) -> str:
    slug = (raw or "").strip()
    if not slug or conn.execute("SELECT 1 FROM categories WHERE slug = ?", (slug,)).fetchone() is None:
        raise _bad(MSG_CATEGORY)
    return slug


def validate_village(raw: str | None) -> str:
    village = normalize_village(raw or "")
    if not 2 <= len(village) <= 60 or not has_letter(village):
        raise _bad(MSG_VILLAGE)
    return village


def validate_experience(raw: str | int | None) -> int | None:
    """Accept a form string ('' = not given) or a JSON int / None."""
    if raw is None:
        return None
    if isinstance(raw, bool):
        raise _bad(MSG_EXPERIENCE)
    if isinstance(raw, int):
        if not 0 <= raw <= 60:
            raise _bad(MSG_EXPERIENCE)
        return raw
    text = str(raw).strip()
    if text == "":
        return None
    if not text.isdigit():
        raise _bad(MSG_EXPERIENCE)
    years = int(text)
    if not 0 <= years <= 60:
        raise _bad(MSG_EXPERIENCE)
    return years


def _detect_image_type(data: bytes) -> str | None:
    """Detect JPEG/PNG/WEBP from the file's first bytes (more reliable than the browser's type)."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


async def read_photo(photo: UploadFile | None) -> tuple[bytes, str] | None:
    """Return (bytes, content_type) for a valid photo, None when no photo was sent."""
    # Browsers send an empty file part (filename "") when nothing was chosen.
    if photo is None or not photo.filename:
        return None
    data = await photo.read(MAX_PHOTO_BYTES + 1)
    if len(data) == 0:
        return None
    if len(data) > MAX_PHOTO_BYTES:
        raise _bad(MSG_PHOTO_SIZE)
    content_type = _detect_image_type(data)
    if content_type is None:
        raise _bad(MSG_PHOTO_TYPE)
    return data, content_type


def save_photo(conn: Any, worker_id: int, data: bytes, content_type: str) -> None:
    """Store (or replace) the worker's photo inside the database; caller commits."""
    conn.execute("DELETE FROM worker_photos WHERE worker_id = ?", (worker_id,))
    conn.execute(
        "INSERT INTO worker_photos (worker_id, content_type, data, updated_at) VALUES (?, ?, ?, ?)",
        (worker_id, content_type, data, now_text()),
    )
    # New version in the URL so phones don't keep showing an old cached photo.
    conn.execute("UPDATE workers SET photo_version = ? WHERE id = ?", (secrets.token_hex(4), worker_id))


def fetch_worker(conn: Any, worker_id: int, approved_only: bool = True) -> dict | None:
    row = conn.execute(WORKER_SELECT + " WHERE w.id = ?", (worker_id,)).fetchone()
    if row is None or (approved_only and row["approval_status"] != "approved"):
        return None
    return row_to_worker(row)


# ---------- routes ----------

@router.get("/api/workers", summary="List approved workers (filter by service, village, search text)")
def list_workers(
    category: str | None = None,
    village: str | None = None,
    q: str | None = None,
) -> list[dict]:
    where = ["w.approval_status = 'approved'"]
    params: list = []

    category = (category or "").strip()
    if category:
        where.append("w.category_slug = ?")
        params.append(category)

    village = _clean(village)
    if village:
        where.append("LOWER(w.village) = LOWER(?)")
        params.append(village)

    # Every word must match the name, village or service: "plumber tenali" finds plumbers in Tenali.
    # like_contains() escapes % and _ so they are searched as normal characters.
    for word in _clean(q)[:100].split()[:5]:
        where.append(
            "(" + " OR ".join(
                f"LOWER({col}) LIKE ? ESCAPE '\\'"
                for col in ("w.name", "w.village", "c.name_en", "c.slug", "c.name_te")
            ) + ")"
        )
        params.extend([like_contains(word)] * 5)

    sql = WORKER_SELECT + " WHERE " + " AND ".join(where) + ORDER_BY
    with closing(get_conn()) as conn:
        rows = conn.execute(sql, params).fetchall()
    return [row_to_worker(r) for r in rows]


@router.get("/api/workers/{worker_id}", summary="Get one approved worker")
def get_worker(worker_id: int = Path(ge=1, le=MAX_ID)) -> dict:
    with closing(get_conn()) as conn:
        worker = fetch_worker(conn, worker_id)
    if worker is None:
        raise HTTPException(status_code=404, detail=MSG_NOT_FOUND)
    return worker


@router.post("/api/workers", status_code=201, summary="Register a new worker (waits for admin approval)")
async def create_worker(
    name: str | None = Form(default=None),
    phone: str | None = Form(default=None),
    category_slug: str | None = Form(default=None),
    village: str | None = Form(default=None),
    experience_years: str | None = Form(default=None),
    photo: UploadFile | None = File(default=None),
) -> dict:
    # Validate in the same order as the form, so the first message matches the first wrong field.
    clean_name = validate_name(name)
    clean_phone = normalize_phone(phone)
    if not (category_slug or "").strip():
        raise _bad(MSG_CATEGORY)
    clean_village = validate_village(village)
    years = validate_experience(experience_years)
    photo_data = await read_photo(photo)

    with closing(get_conn()) as conn:
        if storage_full(conn):
            raise HTTPException(status_code=507, detail=STORAGE_FULL_MESSAGE)
        slug = validate_category(conn, category_slug)
        if conn.execute("SELECT 1 FROM workers WHERE phone = ?", (clean_phone,)).fetchone():
            raise HTTPException(status_code=409, detail=MSG_DUPLICATE)

        try:
            cur = conn.execute(
                "INSERT INTO workers (name, phone, category_slug, village, experience_years, approval_status, created_at)"
                " VALUES (?, ?, ?, ?, ?, 'pending', ?) RETURNING id",
                (clean_name, clean_phone, slug, clean_village, years, now_text()),
            )
            worker_id = int(cur.fetchone()[0])
            if photo_data:
                save_photo(conn, worker_id, *photo_data)
            conn.commit()
        except IntegrityError:
            # Another registration with the same phone won the race.
            conn.rollback()
            raise HTTPException(status_code=409, detail=MSG_DUPLICATE)
        # Pending workers are hidden from the public, but the new worker gets their own record back.
        worker = fetch_worker(conn, worker_id, approved_only=False)
    return worker


@router.get(
    "/api/workers/{worker_id}/photo",
    summary="A worker's photo (image bytes)",
    response_class=Response,
    responses={200: {"content": {"image/jpeg": {}}}, 404: {"description": "No photo"}},
)
def get_worker_photo(worker_id: int = Path(ge=1, le=MAX_ID)) -> Response:
    with closing(get_conn()) as conn:
        row = conn.execute(
            "SELECT content_type, data FROM worker_photos WHERE worker_id = ?", (worker_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Photo not found / ఫోటో లేదు")
    # The URL carries ?v=<version>, so a changed photo gets a new URL: safe to cache for a year.
    return Response(
        content=bytes(row["data"]),
        media_type=row["content_type"],
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )

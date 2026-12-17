"""Ratings & reviews for workers.

GET  /api/workers/{worker_id}/reviews  -> newest first
POST /api/workers/{worker_id}/reviews  -> 201 review (one per device per worker)
"""
import re
from contextlib import closing
from typing import Any

from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field

from app.database import (
    MAX_ID,
    STORAGE_FULL_MESSAGE,
    IntegrityError,
    clean_text,
    get_conn,
    now_text,
    storage_full,
)

router = APIRouter(tags=["Reviews"])

MAX_COMMENT = 300
MAX_NAME = 40

MSG_NO_WORKER = "Worker not found / పనివారు కనబడలేదు"
MSG_BAD_RATING = "Please choose 1 to 5 stars / దయచేసి 1 నుండి 5 నక్షత్రాలు ఎంచుకోండి"
MSG_LONG_COMMENT = (
    "Comment is too long (max 300 letters) / వ్యాఖ్య చాలా పొడవుగా ఉంది (గరిష్టం 300 అక్షరాలు)"
)
MSG_LONG_NAME = "Name is too long (max 40 letters) / పేరు చాలా పొడవుగా ఉంది (గరిష్టం 40 అక్షరాలు)"
MSG_DUPLICATE = "You already rated this worker / మీరు ఇప్పటికే రేటింగ్ ఇచ్చారు"

REVIEW_COLUMNS = "id, rating, comment, customer_name, created_at"


class ReviewIn(BaseModel):
    # rating is validated by hand so a bad value gets the friendly 400, not a 422.
    rating: Any = None
    comment: str | None = ""
    customer_name: str | None = ""
    device_id: str = Field(min_length=8, max_length=64)


def _parse_rating(value: Any) -> int:
    """Return an int 1-5 or raise the friendly 400."""
    if isinstance(value, bool):
        raise HTTPException(status_code=400, detail=MSG_BAD_RATING)
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if not isinstance(value, int) or not 1 <= value <= 5:
        raise HTTPException(status_code=400, detail=MSG_BAD_RATING)
    return value


def _ensure_approved_worker(conn: Any, worker_id: int) -> None:
    row = conn.execute(
        "SELECT 1 FROM workers WHERE id = ? AND approval_status = 'approved'", (worker_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=MSG_NO_WORKER)


def _row_to_review(row: Any) -> dict:
    return {
        "id": int(row["id"]),
        "rating": row["rating"],
        "comment": row["comment"],
        "customer_name": row["customer_name"],
        "created_at": row["created_at"],
    }


@router.get(
    "/api/workers/{worker_id}/reviews",
    summary="List reviews of an approved worker (newest first)",
)
def list_reviews(worker_id: int = Path(ge=1, le=MAX_ID)) -> list[dict]:
    with closing(get_conn()) as conn:
        _ensure_approved_worker(conn, worker_id)
        rows = conn.execute(
            f"SELECT {REVIEW_COLUMNS} FROM reviews WHERE worker_id = ? "
            "ORDER BY created_at DESC, id DESC",
            (worker_id,),
        ).fetchall()
    return [_row_to_review(r) for r in rows]


@router.post(
    "/api/workers/{worker_id}/reviews",
    status_code=201,
    summary="Add a 1-5 star review (one per device per worker)",
)
def create_review(body: ReviewIn, worker_id: int = Path(ge=1, le=MAX_ID)) -> dict:
    rating = _parse_rating(body.rating)
    # Keep line breaks in the comment (at most one empty line) but drop invisible characters.
    lines = [clean_text(line) for line in (body.comment or "").splitlines()]
    comment = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    customer_name = clean_text(body.customer_name)
    device_id = body.device_id.strip()
    if len(device_id) < 8:
        raise HTTPException(status_code=422, detail="Invalid device id / పరికరం ఐడి సరిగా లేదు")

    if len(comment) > MAX_COMMENT:
        raise HTTPException(status_code=400, detail=MSG_LONG_COMMENT)
    if len(customer_name) > MAX_NAME:
        raise HTTPException(status_code=400, detail=MSG_LONG_NAME)

    with closing(get_conn()) as conn:
        _ensure_approved_worker(conn, worker_id)
        if storage_full(conn):
            raise HTTPException(status_code=507, detail=STORAGE_FULL_MESSAGE)
        try:
            row = conn.execute(
                "INSERT INTO reviews (worker_id, rating, comment, customer_name, device_id, created_at) "
                f"VALUES (?, ?, ?, ?, ?, ?) RETURNING {REVIEW_COLUMNS}",
                (worker_id, rating, comment, customer_name, device_id, now_text()),
            ).fetchone()
            conn.commit()
        except IntegrityError:
            conn.rollback()
            raise HTTPException(status_code=409, detail=MSG_DUPLICATE)
    return _row_to_review(row)

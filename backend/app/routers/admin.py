"""Admin endpoints (HTTP Basic): approve/edit/delete workers, delete reviews."""
import os
import sqlite3
from contextlib import closing
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from pydantic import BaseModel

from app.admin_auth import require_admin
from app.database import (
    MAX_ID,
    UPLOAD_DIR,
    WORKER_SELECT,
    get_conn,
    hash_password,
    row_to_worker,
    verify_password,
)
from app.routers.workers import (
    normalize_phone,
    validate_category,
    validate_experience,
    validate_name,
    validate_village,
)

router = APIRouter(tags=["Admin"], dependencies=[Depends(require_admin)])

STATUSES = ("pending", "approved", "rejected")
WORKER_NOT_FOUND = "Worker not found / పనివారు కనబడలేదు"
REVIEW_NOT_FOUND = "Review not found / రివ్యూ కనబడలేదు"
BAD_STATUS = "Status must be pending, approved or rejected / స్థితి సరిగా లేదు"
WRONG_CURRENT = "Old password is wrong / పాత పాస్‌వర్డ్ తప్పు"
BAD_NEW_PASSWORD = (
    "New password must be 8 to 100 characters / "
    "కొత్త పాస్‌వర్డ్ 8 నుండి 100 అక్షరాలు ఉండాలి"
)
DUPLICATE_PHONE = "This mobile number is already registered / ఈ మొబైల్ నంబర్ ఇప్పటికే నమోదు అయింది"

# Pending first, then newest first.
ADMIN_ORDER = (
    " ORDER BY CASE w.approval_status WHEN 'pending' THEN 0 ELSE 1 END,"
    " w.created_at DESC, w.id DESC"
)


class WorkerUpdate(BaseModel):
    """All fields optional; only the fields actually sent are changed."""

    name: str | None = None
    phone: str | None = None
    category_slug: str | None = None
    village: str | None = None
    experience_years: int | str | None = None
    approval_status: str | None = None


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


def _fetch_worker(conn: sqlite3.Connection, worker_id: int) -> dict:
    row = conn.execute(WORKER_SELECT + " WHERE w.id = ? GROUP BY w.id", (worker_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=WORKER_NOT_FOUND)
    return row_to_worker(row)


def _clean_updates(conn: sqlite3.Connection, fields: dict) -> dict:
    """Validate each sent field with the registration helpers; returns column -> value."""
    clean: dict = {}
    if "name" in fields:
        clean["name"] = validate_name(fields["name"])
    if "phone" in fields:
        clean["phone"] = normalize_phone(fields["phone"])
    if "category_slug" in fields:
        clean["category_slug"] = validate_category(conn, fields["category_slug"])
    if "village" in fields:
        clean["village"] = validate_village(fields["village"])
    if "experience_years" in fields:
        value = fields["experience_years"]
        clean["experience_years"] = validate_experience(None if value is None else str(value))
    if "approval_status" in fields:
        if fields["approval_status"] not in STATUSES:
            raise HTTPException(status_code=400, detail=BAD_STATUS)
        clean["approval_status"] = fields["approval_status"]
    return clean


def _remove_photo(photo_path: str | None) -> None:
    if not photo_path:
        return
    # basename() keeps the delete inside UPLOAD_DIR even if the stored value is odd.
    file_path = os.path.join(UPLOAD_DIR, os.path.basename(photo_path))
    try:
        os.remove(file_path)
    except OSError:
        pass


@router.post("/api/admin/check", summary="Check admin username and password")
def admin_check(username: str = Depends(require_admin)) -> dict:
    return {"ok": True, "username": username}


@router.post("/api/admin/password", summary="Change the logged-in admin's password")
def admin_change_password(body: PasswordChange, username: str = Depends(require_admin)) -> dict:
    new = body.new_password
    if not 8 <= len(new) <= 100 or new != new.strip():
        raise HTTPException(status_code=400, detail=BAD_NEW_PASSWORD)
    with closing(get_conn()) as conn:
        row = conn.execute("SELECT password_hash FROM admins WHERE username = ?", (username,)).fetchone()
        if row is None or not verify_password(body.current_password, row["password_hash"]):
            raise HTTPException(status_code=400, detail=WRONG_CURRENT)
        conn.execute(
            "UPDATE admins SET password_hash = ? WHERE username = ?", (hash_password(new), username)
        )
        conn.commit()
    return {"ok": True}


@router.get("/api/admin/workers", summary="List all workers (pending first, then newest)")
def admin_list_workers(
    status: Literal["pending", "approved", "rejected"] | None = Query(default=None),
) -> list[dict]:
    where, params = "", ()
    if status is not None:
        where, params = " WHERE w.approval_status = ?", (status,)
    sql = WORKER_SELECT + where + " GROUP BY w.id" + ADMIN_ORDER
    with closing(get_conn()) as conn:
        rows = conn.execute(sql, params).fetchall()
    return [row_to_worker(row) for row in rows]


@router.patch("/api/admin/workers/{worker_id}", summary="Update a worker or approve/reject them")
def admin_update_worker(body: WorkerUpdate, worker_id: int = Path(ge=1, le=MAX_ID)) -> dict:
    fields = body.model_dump(exclude_unset=True)
    with closing(get_conn()) as conn:
        if conn.execute("SELECT 1 FROM workers WHERE id = ?", (worker_id,)).fetchone() is None:
            raise HTTPException(status_code=404, detail=WORKER_NOT_FOUND)
        clean = _clean_updates(conn, fields)
        if clean:
            # Column names come only from the fixed keys in _clean_updates, never from input.
            assignments = ", ".join(f"{column} = ?" for column in clean)
            try:
                conn.execute(
                    f"UPDATE workers SET {assignments} WHERE id = ?",
                    (*clean.values(), worker_id),
                )
            except sqlite3.IntegrityError:
                raise HTTPException(status_code=409, detail=DUPLICATE_PHONE)
            conn.commit()
        return _fetch_worker(conn, worker_id)


@router.delete("/api/admin/workers/{worker_id}", status_code=204, summary="Delete a worker")
def admin_delete_worker(worker_id: int = Path(ge=1, le=MAX_ID)) -> Response:
    with closing(get_conn()) as conn:
        row = conn.execute("SELECT photo_path FROM workers WHERE id = ?", (worker_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail=WORKER_NOT_FOUND)
        conn.execute("DELETE FROM workers WHERE id = ?", (worker_id,))
        conn.commit()
    _remove_photo(row["photo_path"])
    return Response(status_code=204)


@router.get("/api/admin/reviews", summary="List all reviews (newest first)")
def admin_list_reviews() -> list[dict]:
    sql = (
        "SELECT r.id, r.worker_id, w.name AS worker_name, r.rating, r.comment, "
        "r.customer_name, r.created_at "
        "FROM reviews r JOIN workers w ON w.id = r.worker_id "
        "ORDER BY r.created_at DESC, r.id DESC"
    )
    with closing(get_conn()) as conn:
        rows = conn.execute(sql).fetchall()
    return [dict(row) for row in rows]


@router.delete("/api/admin/reviews/{review_id}", status_code=204, summary="Delete a review")
def admin_delete_review(review_id: int = Path(ge=1, le=MAX_ID)) -> Response:
    with closing(get_conn()) as conn:
        cur = conn.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail=REVIEW_NOT_FOUND)
        conn.commit()
    return Response(status_code=204)

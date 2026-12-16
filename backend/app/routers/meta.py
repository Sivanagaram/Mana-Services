"""Health, categories and villages (public)."""
from contextlib import closing

from fastapi import APIRouter

from app.database import get_conn

router = APIRouter(tags=["Meta"])


@router.get("/api/health", summary="Health check")
def health() -> dict:
    return {"status": "ok"}


@router.get("/api/categories", summary="List service categories with approved worker counts")
def list_categories() -> list[dict]:
    sql = (
        "SELECT c.slug, c.name_en, c.name_te, c.icon, COUNT(w.id) AS worker_count "
        "FROM categories c "
        "LEFT JOIN workers w ON w.category_slug = c.slug AND w.approval_status = 'approved' "
        "GROUP BY c.slug ORDER BY c.sort_order"
    )
    with closing(get_conn()) as conn:
        rows = conn.execute(sql).fetchall()
    return [dict(row) for row in rows]


@router.get("/api/villages", summary="List villages that have approved workers")
def list_villages() -> list[str]:
    sql = (
        "SELECT DISTINCT village FROM workers "
        "WHERE approval_status = 'approved' ORDER BY village"
    )
    with closing(get_conn()) as conn:
        rows = conn.execute(sql).fetchall()
    return [row["village"] for row in rows]

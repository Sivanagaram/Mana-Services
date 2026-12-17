"""Health, categories and villages (public)."""
from contextlib import closing

from fastapi import APIRouter, HTTPException

from app.database import IS_POSTGRES, get_conn

router = APIRouter(tags=["Meta"])


@router.get("/api/health", summary="Health check")
def health() -> dict:
    try:
        with closing(get_conn()) as conn:
            conn.execute("SELECT 1").fetchone()
    except Exception:
        raise HTTPException(status_code=503, detail="Database not reachable / డేటాబేస్ అందుబాటులో లేదు")
    return {"status": "ok", "database": "postgres" if IS_POSTGRES else "sqlite"}


@router.get("/api/categories", summary="List service categories with approved worker counts")
def list_categories() -> list[dict]:
    sql = (
        "SELECT c.slug, c.name_en, c.name_te, c.icon, c.sort_order, COUNT(w.id) AS worker_count "
        "FROM categories c "
        "LEFT JOIN workers w ON w.category_slug = c.slug AND w.approval_status = 'approved' "
        "GROUP BY c.slug, c.name_en, c.name_te, c.icon, c.sort_order ORDER BY c.sort_order"
    )
    with closing(get_conn()) as conn:
        rows = conn.execute(sql).fetchall()
    return [
        {
            "slug": r["slug"],
            "name_en": r["name_en"],
            "name_te": r["name_te"],
            "icon": r["icon"],
            "worker_count": int(r["worker_count"]),
        }
        for r in rows
    ]


@router.get("/api/villages", summary="List villages that have approved workers")
def list_villages() -> list[str]:
    sql = (
        "SELECT DISTINCT village FROM workers "
        "WHERE approval_status = 'approved' ORDER BY village"
    )
    with closing(get_conn()) as conn:
        rows = conn.execute(sql).fetchall()
    return [row["village"] for row in rows]

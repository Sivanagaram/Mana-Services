"""Mana Services API entry point.

Run from backend/:  venv/Scripts/python.exe -m uvicorn app.main:app --reload
"""
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app import database
from app.routers import admin, meta, reviews, workers


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    database.init_db()
    yield


DEFAULT_CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"


def cors_origins() -> list[str]:
    raw = os.environ.get("MANA_CORS_ORIGINS", DEFAULT_CORS_ORIGINS)
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


app = FastAPI(
    title="Mana Services API",
    description="Local home-services directory: find workers, call them, rate them.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

def _include(router: APIRouter, tag: str) -> None:
    # Group endpoints in Swagger (/docs), unless the router already set its own tags.
    app.include_router(router, tags=None if router.tags else [tag])


_include(meta.router, "Meta")
_include(workers.router, "Workers")
_include(reviews.router, "Reviews")
_include(admin.router, "Admin")

app.mount("/uploads", StaticFiles(directory=database.UPLOAD_DIR), name="uploads")

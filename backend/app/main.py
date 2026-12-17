"""Mana Services API entry point.

Run from backend/:  venv/Scripts/python.exe -m uvicorn app.main:app --reload --port 8010
On Vercel the same `app` is served by index.py.
"""
import os
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware

from app import database
from app.routers import admin, meta, reviews, workers


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    database.reset_ready()
    database.ensure_ready()
    yield


DEFAULT_CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"


def cors_origins() -> list[str]:
    raw = os.environ.get("MANA_CORS_ORIGINS", DEFAULT_CORS_ORIGINS)
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]


app = FastAPI(
    title="Mana Services API",
    description="Local home-services directory: find workers, call them, rate them.",
    lifespan=lifespan,
)


@app.middleware("http")
async def make_sure_db_is_ready(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    # Serverless hosts may not run the startup hook, so the first request creates the tables.
    await run_in_threadpool(database.ensure_ready)
    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    # Optional, e.g. https://mana-services-.*\.vercel\.app for Vercel preview links.
    allow_origin_regex=os.environ.get("MANA_CORS_ORIGIN_REGEX") or None,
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

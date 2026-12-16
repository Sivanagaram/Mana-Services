"""Username/password (HTTP Basic) check for the admin endpoints."""
import threading
import time
from contextlib import closing

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from app.database import get_conn, verify_password

# auto_error=False so a missing header gets our friendly bilingual 401, not FastAPI's default.
basic_auth = HTTPBasic(auto_error=False)

WRONG_LOGIN = "Wrong username or password / తప్పు వివరాలు"
TOO_MANY = (
    "Too many wrong tries. Please wait 15 minutes and try again / "
    "చాలా సార్లు తప్పు వివరాలు ఇచ్చారు. 15 నిమిషాలు ఆగి మళ్ళీ ప్రయత్నించండి"
)

# Stop password guessing: after MAX_FAILS wrong logins from one address in WINDOW seconds,
# that address must wait. Kept in memory only (resets when the server restarts).
MAX_FAILS = 10
WINDOW = 15 * 60
_fails: dict[str, list[float]] = {}
_lock = threading.Lock()


def _client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _recent_fails(key: str, now: float) -> list[float]:
    recent = [t for t in _fails.get(key, []) if now - t < WINDOW]
    if recent:
        _fails[key] = recent
    else:
        _fails.pop(key, None)
    return recent


def _unauthorized() -> HTTPException:
    # No "WWW-Authenticate: Basic" header on purpose: with it, the browser opens its own
    # username/password popup on top of our admin login screen.
    return HTTPException(status_code=401, detail=WRONG_LOGIN)


def require_admin(
    request: Request,
    credentials: HTTPBasicCredentials | None = Depends(basic_auth),
) -> str:
    """FastAPI dependency: returns the admin username or raises 401 (or 429 when locked)."""
    key = _client_key(request)
    now = time.time()
    with _lock:
        if len(_recent_fails(key, now)) >= MAX_FAILS:
            raise HTTPException(status_code=429, detail=TOO_MANY)

    if credentials is None:
        raise _unauthorized()
    with closing(get_conn()) as conn:
        row = conn.execute(
            "SELECT password_hash FROM admins WHERE username = ?",
            (credentials.username,),
        ).fetchone()
    if row is None or not verify_password(credentials.password, row["password_hash"]):
        with _lock:
            _fails.setdefault(key, []).append(now)
        raise _unauthorized()

    with _lock:
        _fails.pop(key, None)
    return credentials.username


def reset_login_limits() -> None:
    """Forget all failed logins (used by tests)."""
    with _lock:
        _fails.clear()

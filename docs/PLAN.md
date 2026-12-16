# Mana Services – Project Plan & Contracts

This file is the **single source of truth** for all subagents. If something is not
covered here, do NOT invent a cross-team change — report it to the orchestrator.

## 1. Goal (keep it SIMPLE)

A local home-services directory. Customers pick a service (big icon), pick a village,
see workers, and press **Call Now** (opens phone dialer). Workers register with a tiny
form. Customers can give 1–5 stars + a short review. A simple PIN-protected admin page.

Users may be uneducated or new to smartphones:
- Big buttons (min 56px tall), big text (base 18px), big emoji icons.
- Every label in **English + Telugu** (e.g. "Call Now / కాల్ చేయండి").
- Simple words. No technical jargon. Few steps. One main action per screen.
- NO payments, bookings, chat, subscriptions, logins for customers, dashboards/charts.

## 2. Tech stack

- Frontend: React 19 + Vite, `react-router-dom`, plain CSS. Emoji for icons. **No other npm libraries.**
- Backend: Python FastAPI, stdlib `sqlite3` (no ORM), `python-multipart` for uploads.
- DB: SQLite file. PWA: manifest + small service worker.
- Python: `backend/venv/Scripts/python.exe` (Windows). Already installed: fastapi, uvicorn, python-multipart, pytest, httpx. **Do not pip install anything.**

## 3. Folder structure & file ownership

Only the owner may create/edit a file. Need a change in someone else's file? Tell the orchestrator.

```
Mana service/
├─ docs/PLAN.md                          Orchestrator
├─ README.md                             Orchestrator
├─ backend/
│  ├─ requirements.txt                   Orchestrator
│  ├─ app/
│  │  ├─ __init__.py                     Database Developer (empty)
│  │  ├─ database.py                     Database Developer
│  │  ├─ seed.py                         Database Developer
│  │  ├─ main.py                         Backend API Developer
│  │  ├─ admin_auth.py                   Backend API Developer
│  │  └─ routers/
│  │     ├─ __init__.py                  Backend API Developer (empty)
│  │     ├─ meta.py                      Backend API Developer  (categories, villages)
│  │     ├─ admin.py                     Backend API Developer
│  │     ├─ workers.py                   Worker Registration Developer
│  │     └─ reviews.py                   Ratings & Reviews Developer
│  ├─ uploads/                           (runtime, photos)
│  ├─ mana.db                            (runtime)
│  └─ tests/                             Testing & QA Engineer
└─ frontend/
   ├─ index.html, vite.config.js         Frontend UI/UX Developer
   ├─ public/ (manifest, sw.js, icons)   Frontend UI/UX Developer
   └─ src/
      ├─ main.jsx, App.jsx, index.css    Frontend UI/UX Developer
      ├─ api.js                          Frontend UI/UX Developer (ALL api functions, see §6)
      ├─ components/Bi.jsx               Frontend UI/UX Developer
      ├─ components/Header.jsx, Footer.jsx, WorkerCard.jsx, CallButton.jsx, VillagePicker.jsx   Frontend UI/UX
      ├─ pages/HomePage.jsx, AllServicesPage.jsx, ListingPage.jsx,
      │        WorkerDetailsPage.jsx, AdminPage.jsx                                  Frontend UI/UX
      ├─ pages/RegisterPage.jsx, pages/RegisterPage.css                             Worker Registration Developer
      └─ components/reviews/StarRating.jsx, ReviewForm.jsx, ReviewList.jsx, reviews.css   Ratings & Reviews Developer
```

Delete the Vite demo files (`App.css`, `src/assets/`, `public/vite.svg`) — Frontend UI/UX owns that.

## 4. Database schema (SQLite) — owner: Database Developer

`PRAGMA foreign_keys = ON` on every connection.

```sql
CREATE TABLE IF NOT EXISTS categories (
  slug        TEXT PRIMARY KEY,
  name_en     TEXT NOT NULL,
  name_te     TEXT NOT NULL,
  icon        TEXT NOT NULL,          -- emoji
  sort_order  INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS workers (
  id                INTEGER PRIMARY KEY AUTOINCREMENT,
  name              TEXT NOT NULL,
  phone             TEXT NOT NULL UNIQUE,     -- 10 digits, no +91
  category_slug     TEXT NOT NULL REFERENCES categories(slug),
  village           TEXT NOT NULL,            -- stored trimmed, Title Case
  experience_years  INTEGER,                  -- NULL = not given
  photo_path        TEXT,                     -- file name inside uploads/, NULL = none
  approval_status   TEXT NOT NULL DEFAULT 'pending'
                    CHECK (approval_status IN ('pending','approved','rejected')),
  created_at        TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS admins (
  id             INTEGER PRIMARY KEY AUTOINCREMENT,
  username       TEXT NOT NULL UNIQUE,
  password_hash  TEXT NOT NULL              -- "pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>"
);
CREATE INDEX IF NOT EXISTS idx_workers_cat_village ON workers(category_slug, village);

CREATE TABLE IF NOT EXISTS reviews (
  id             INTEGER PRIMARY KEY AUTOINCREMENT,
  worker_id      INTEGER NOT NULL REFERENCES workers(id) ON DELETE CASCADE,
  rating         INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
  comment        TEXT NOT NULL DEFAULT '',
  customer_name  TEXT NOT NULL DEFAULT '',
  device_id      TEXT NOT NULL,               -- random id kept in customer's browser
  created_at     TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE (worker_id, device_id)               -- one review per device per worker
);
```

Relationships: category 1—N workers; worker 1—N reviews (cascade delete).
**Only `approved` workers are visible to customers.** New registrations start as `pending`.
Duplicate workers prevented by UNIQUE phone; duplicate reviews by UNIQUE(worker_id, device_id).
Average rating / review count are always computed from `reviews` (never stored, never writable).

> Column name mapping to the original brief: full_name→`name`, mobile_number→`phone`,
> category_id→`category_slug`, experience→`experience_years`, profile_photo→`photo_path`,
> category_name→`name_en`, category_name_telugu→`name_te`, review_text→`comment`.

### Categories (exact seed values)

| slug | name_en | name_te | icon | sort |
|---|---|---|---|---|
| electrician | Electrician | ఎలక్ట్రీషియన్ | ⚡ | 1 |
| plumber | Plumber | ప్లంబర్ | 🚰 | 2 |
| carpenter | Carpenter | వడ్రంగి | 🪚 | 3 |
| barber | Barber | బార్బర్ | 💈 | 4 |
| painter | Painter | పెయింటర్ | 🎨 | 5 |
| mechanic | Mechanic | మెకానిక్ | 🔧 | 6 |
| house-cleaning | House Cleaning | ఇంటి శుభ్రత | 🧹 | 7 |
| ac-repair | AC Repair | ఏసీ రిపేర్ | ❄️ | 8 |
| washing-machine-repair | Washing Machine Repair | వాషింగ్ మెషిన్ రిపేర్ | 🧺 | 9 |
| ro-repair | RO Water Purifier Repair | ఆర్ఓ వాటర్ ఫిల్టర్ రిపేర్ | 💧 | 10 |
| other | Other Services | ఇతర సేవలు | 🛠️ | 11 |

### `app/database.py` public API (other backend agents import ONLY these)

```python
DB_PATH: str          # env MANA_DB_PATH, default backend/mana.db
UPLOAD_DIR: str       # env MANA_UPLOAD_DIR, default backend/uploads (created if missing)

def get_conn() -> sqlite3.Connection
    # new connection, row_factory = sqlite3.Row, foreign_keys ON. Caller closes it
    # (use `with closing(get_conn()) as conn:` + `conn.commit()`).

def init_db() -> None
    # create tables, upsert the 11 categories, ensure_default_admin(conn), then seed.seed_if_empty(conn).
    # Migration: if an old workers table has `is_active` and no `approval_status`, simplest is to
    # drop & recreate (dev only, no real data yet) — acceptable.

def hash_password(password: str) -> str            # hashlib.pbkdf2_hmac sha256, 200_000 iters, random 16-byte salt
def verify_password(password: str, stored: str) -> bool   # constant-time compare (hmac.compare_digest)
def ensure_default_admin(conn) -> None
    # if admins table empty: insert username env MANA_ADMIN_USERNAME (default "admin"),
    # password env MANA_ADMIN_PASSWORD (default "admin123").

WORKER_SELECT: str
    # SELECT ... FROM workers w JOIN categories c ... LEFT JOIN reviews r ...
    # It ends right after the joins, with NO WHERE / GROUP BY. Callers write:
    #   WORKER_SELECT + " WHERE w.approval_status = 'approved' AND ... GROUP BY w.id ORDER BY ..."
    #   (use w.name, not bare name, in ORDER BY)
    # Columns produced: w.*, c.name_en, c.name_te, c.icon,
    #   ROUND(COALESCE(AVG(r.rating),0),1) AS avg_rating, COUNT(r.id) AS review_count

def row_to_worker(row) -> dict   # converts a WORKER_SELECT row to the Worker JSON (§5)
def normalize_village(text: str) -> str   # strip, collapse spaces, Title Case
```

### Seed data (`seed.py`, `seed_if_empty(conn)` — only runs if workers table is empty)
~20 sample workers across most categories in villages: Tenali, Mangalagiri, Ponnur,
Bapatla, Guntur. Realistic Telugu-region names, fake numbers in the form `9000000xxx`,
no photos, experience 1–25 or NULL. ~30 sample reviews (device_id `seed-<n>`), mixed
ratings, short simple comments (some English, some Telugu).
All seed workers `approved`, plus 2 extra `pending` sample workers (so the admin approval screen has something to show).

## 5. API contract (all under `/api`, JSON, UTF-8)

Errors: `{"detail": "<English message> / <Telugu message>"}` with proper status code.
FastAPI's default 422 validation errors are acceptable for malformed requests, but the
common user mistakes listed below must return the friendly 400 message.

### Worker object
```json
{
  "id": 1, "name": "Ramesh", "phone": "9000000001",
  "category_slug": "electrician", "category_name_en": "Electrician",
  "category_name_te": "ఎలక్ట్రీషియన్", "category_icon": "⚡",
  "village": "Tenali", "experience_years": 5,        // or null
  "photo_url": "/uploads/abc.jpg",                    // or null
  "avg_rating": 4.3, "review_count": 7,               // 0 and 0 when no reviews
  "approval_status": "approved", "created_at": "2026-12-14 10:00:00"
}
```
Public endpoints (meta, workers, reviews) only ever count/show/accept reviews for `approved` workers;
a non-approved worker id behaves like a missing one (404).

Swagger docs: FastAPI default at `/docs` (keep it; give routers `tags=[...]` and short summaries).

### Meta — owner: Backend API Developer (`routers/meta.py`)
- `GET /api/health` → `{"status":"ok"}`
- `GET /api/categories` → `[{slug,name_en,name_te,icon,worker_count}]` ordered by sort_order; worker_count = approved workers.
- `GET /api/villages` → `["Bapatla","Guntur",...]` distinct villages of approved workers, sorted.

### Workers — owner: Worker Registration Developer (`routers/workers.py`)
- `GET /api/workers?category=<slug>&village=<name>&q=<text>` → `[Worker]` approved only.
  All params optional. `village` match is case-insensitive exact. `q` = case-insensitive
  substring on worker name, village, category name_en, or name_te. Order: avg_rating DESC, review_count DESC, name.
- `GET /api/workers/{id}` → Worker (approved only) or 404.
- `POST /api/workers` — `multipart/form-data` fields:
  `name` (2–60 chars), `phone` (accept spaces/dashes/+91 prefix, normalise to 10 digits starting 6–9),
  `category_slug` (must exist), `village` (2–60, normalised), `experience_years` (optional, 0–60, empty string = null),
  `photo` (optional file; jpg/png/webp; ≤ 5 MB; saved to UPLOAD_DIR as `<uuid>.<ext>`).
  New worker is saved with `approval_status = 'pending'`.
  → **201** Worker. Errors: 400 friendly message for each bad field; **409** if phone already registered
  ("This mobile number is already registered / ఈ మొబైల్ నంబర్ ఇప్పటికే నమోదు అయింది").

### Reviews — owner: Ratings & Reviews Developer (`routers/reviews.py`)
- `GET /api/workers/{id}/reviews` → `[{id, rating, comment, customer_name, created_at}]` newest first. 404 if worker missing.
- `POST /api/workers/{id}/reviews` JSON `{rating:int 1–5, comment?:str ≤300, customer_name?:str ≤40, device_id:str 8–64}`
  → **201** review object. 400 bad rating. 404 no worker. **409** duplicate (same worker+device)
  ("You already rated this worker / మీరు ఇప్పటికే రేటింగ్ ఇచ్చారు").
  Never return `device_id` in responses.

### Admin — owner: Backend API Developer (`routers/admin.py`, `admin_auth.py`)
All use **HTTP Basic auth** (`fastapi.security.HTTPBasic`; works with Swagger's Authorize button),
checked against the `admins` table with `verify_password`. Wrong/missing → 401 "Wrong username or password / తప్పు వివరాలు".
`admin_auth.py` exposes dependency `require_admin` returning the username.
- `POST /api/admin/check` → `{"ok": true, "username": "admin"}`
- `POST /api/admin/password` `{current_password, new_password (8–100)}` → `{"ok": true}`; 400 wrong old / bad new
- Any admin call: 10 wrong logins from one address in 15 min → 429 (in-memory, resets on restart). 401 has no `WWW-Authenticate` header (avoids the browser popup).
- `GET /api/admin/workers?status=pending|approved|rejected` (status optional) → `[Worker]` all statuses, pending first then newest first.
- `PATCH /api/admin/workers/{id}` JSON, all fields optional:
  `{name, phone, category_slug, village, experience_years, approval_status}` → Worker.
  Same validation rules/messages as registration (409 duplicate phone). This is the
  **update worker** and **approval** API (approve = `{"approval_status":"approved"}`).
  To avoid duplicating validation, the Worker Registration Dev exposes pure helper functions in
  `routers/workers.py`: `validate_name(s)`, `normalize_phone(s)`, `validate_village(s)`,
  `validate_experience(v)`, `validate_category(conn, slug)` — each returns the clean value or raises HTTPException(400).
- `DELETE /api/admin/workers/{id}` → 204 (also deletes photo file; reviews cascade).
- `GET /api/admin/reviews` → `[{id, worker_id, worker_name, rating, comment, customer_name, created_at}]` newest first.
- `DELETE /api/admin/reviews/{id}` → 204.

### `main.py` (Backend API Developer)
Creates `app`, calls `init_db()` on startup (lifespan), CORS origins from env `MANA_CORS_ORIGINS`
(comma-separated, default `http://localhost:5173,http://127.0.0.1:5173`),
includes routers: meta, workers, reviews, admin (each router module exposes `router = APIRouter()`;
paths inside routers are FULL paths e.g. `@router.get("/api/workers")`), mounts `/uploads`
StaticFiles at UPLOAD_DIR. Run: `venv/Scripts/python.exe -m uvicorn app.main:app --reload` from `backend/`.

## 6. Frontend contract

Dev server port 5173; `vite.config.js` proxies `/api` and `/uploads` → `http://127.0.0.1:8000`.

### Routes (App.jsx)
| Path | Page | Owner |
|---|---|---|
| `/` | HomePage – name, welcome, search box, category grid, "Register as Worker" big button | UI/UX |
| `/services` | AllServicesPage – all categories big tiles | UI/UX |
| `/services/:slug` | ListingPage – VillagePicker + WorkerCards (`?village=` in URL) | UI/UX |
| `/worker/:id` | WorkerDetailsPage – big photo, info, Call Now, `<ReviewList>` + `<ReviewForm>` | UI/UX |
| `/register` | RegisterPage | Worker Registration |
| `/admin` | AdminPage – username+password login, tabs: Waiting for approval / All workers / Reviews; Approve / Reject / Edit / Delete worker; delete review | UI/UX |

Layout: `Header` on top, `Footer` at bottom of every page (small: "Mana Services / మన సేవలు",
links Home · All Services · Register · Admin, one line "Call workers directly. No payment in app.").
After registration the success screen says: "Thank you! Your details will be checked and shown
to customers soon / ధన్యవాదాలు! మీ వివరాలు త్వరలో చూపబడతాయి" (no profile link, since pending).

### `src/api.js` exports (UI/UX writes all; others import, never fetch directly)
```js
getCategories()                        -> Promise<Category[]>
getVillages()                          -> Promise<string[]>
getWorkers({category, village, q})     -> Promise<Worker[]>
getWorker(id)                          -> Promise<Worker>
createWorker(formData /* FormData */)  -> Promise<Worker>
getReviews(workerId)                   -> Promise<Review[]>
createReview(workerId, {rating, comment, customer_name})  -> Promise<Review>  // adds device_id itself
getDeviceId()                          -> string  // localStorage 'mana_device_id', crypto.randomUUID fallback
fileUrl(path)                          -> string  // API_BASE + photo_url (use for every <img src>)
admin (creds = {username, password}, sent as Authorization: Basic):
       adminCheck(creds), adminGetWorkers(creds, status?), adminUpdateWorker(creds, id, fields),
       adminDeleteWorker(creds, id), adminGetReviews(creds), adminDeleteReview(creds, id)
```
`API_BASE = import.meta.env.VITE_API_BASE_URL || ''` defined ONCE in api.js (empty = same origin via Vite proxy).
No other file contains an API URL. `frontend/.env.example` documents `VITE_API_BASE_URL=`.
All throw `Error` whose `.message` is the server `detail` (or "Network problem. Please try again / నెట్‌వర్క్ సమస్య"), and `.status` = HTTP status.

### Shared components
- `<Bi en="Call Now" te="కాల్ చేయండి" />` → renders English then Telugu on a smaller second line
  (`<span class="bi"><span class="bi-en">…</span><span class="bi-te">…</span></span>`).
- `<CallButton phone="9000000001" />` → `<a href="tel:+919000000001" class="btn btn-call">📞 Call Now / కాల్ చేయండి</a>`.

### Reviews components (Ratings & Reviews Dev) — props contract
- `<StarRating value={4.3} size="md|lg" />` read-only display; `<StarRating value={n} onChange={fn} size="lg" />` = big tappable stars input.
- `<ReviewList workerId={id} refreshKey={n} />` fetches & shows reviews (or "No reviews yet / ఇంకా రివ్యూలు లేవు").
- `<ReviewForm workerId={id} onSubmitted={() => …} />` stars + optional name + optional comment + big Submit; shows success / "already rated" message.
  WorkerDetailsPage bumps `refreshKey` and reloads the worker (to update average) in `onSubmitted`.

### Global CSS classes (index.css, UI/UX) — others reuse, don't redefine
`.container` `.page-title` `.card` `.btn` `.btn-primary` `.btn-big` (full-width, ≥64px) `.btn-call` (green)
`.btn-danger` `.form-field` (label + input stacked) `.input` (≥56px tall, 18px text) `.error-box` `.success-box`
`.muted` `.bi` `.bi-en` `.bi-te`. CSS variables on `:root`: `--primary` `--call-green` `--danger` `--text` `--bg` `--card` `--radius`.
Agent-specific styles go in their own CSS file with a prefix (`.reg-…`, `.rv-…`).

### PWA
`public/manifest.webmanifest` (name "Mana Services", theme color, SVG + PNG-free icons ok: `icon.svg`),
`public/sw.js` – cache-first for app shell/static files, **network-only for `/api`**; registered in main.jsx in production only.

## 6b. Configuration (environment variables)

| Var | Where | Default |
|---|---|---|
| `MANA_DB_PATH` | backend | `backend/mana.db` |
| `MANA_UPLOAD_DIR` | backend | `backend/uploads` |
| `MANA_CORS_ORIGINS` | backend | `http://localhost:5173,http://127.0.0.1:5173` |
| `MANA_ADMIN_USERNAME` / `MANA_ADMIN_PASSWORD` | backend (first admin only) | `admin` / `admin123` |
| `VITE_API_BASE_URL` | frontend | `` (same origin) |

`backend/.env.example` (Backend API Dev) and `frontend/.env.example` (UI/UX Dev) list them.
No dotenv library: read with `os.environ.get` / `import.meta.env`.

## 7. Coding standards

- Simple, readable code, small functions, comments only where intent isn't obvious.
- Python: type hints, **parameterised SQL only** (never f-string user input into SQL), `HTTPException` for errors,
  close every connection. Pydantic models for JSON bodies.
- React: function components + hooks, no class components, no state libraries. Every async load shows
  loading text ("Loading… / లోడ్ అవుతోంది…") and errors in `.error-box`.
- Accessibility: real `<button>`/`<a>`/`<label for>`; `alt` on images; colour contrast AA; tap targets ≥ 48px.
- All user-visible text bilingual via `<Bi>` or "English / Telugu".
- No new dependencies. No secrets in code except the documented default PIN.

## 8. Work phases

- **Phase 1 (parallel):** Database, Backend API, Worker Registration, Ratings & Reviews, Frontend UI/UX.
  Everyone codes against this contract; backend agents may smoke-test their own router with a tiny
  throwaway FastAPI app + TestClient using temp `MANA_DB_PATH` (don't leave files behind).
- **Phase 2:** Testing & QA writes `backend/tests/`, runs pytest + `npm run build`, reports bugs (doesn't fix others' files).
- **Phase 3:** Orchestrator routes fixes back to owners, integrates, runs the app end to end.

---

## 9. Production (Phase 4) — ZERO COST is a hard rule

The app must cost **nothing** to develop, deploy or maintain. No paid APIs, no AI models,
no paid storage, no credit-card-only services, no SMS/OTP providers. Only free tiers that do not expire.

### 9.1 Hosting choice

| Part | Production | Local dev |
|---|---|---|
| Frontend | **Vercel Hobby** (free), project root `frontend/` | Vite dev server |
| Backend | **Vercel Hobby** Python Function, project root `backend/` (Vercel auto-detects `app/main.py` → `app`) | uvicorn |
| Database | **Neon** free Postgres (0.5 GB, does not expire) via `DATABASE_URL` | SQLite file (no `DATABASE_URL`) |
| Photos | **Stored inside the database** (`worker_photos` table, BYTEA/BLOB) — no extra storage service, persistent, free | same |

Why photos in the DB: no extra account, no API keys, no cost, works identically in SQLite and
Postgres, survives serverless restarts. Photos are shrunk in the browser to ≤ 800 px JPEG
(~50–150 KB), so 0.5 GB holds thousands. Server hard limit: **2 MB** (Vercel body limit is 4.5 MB).
Vercel's filesystem is read-only, so **nothing may write to local disk in production**.

### 9.2 Database layer changes (Database Developer)

`database.py` becomes dual-mode:
- `DATABASE_URL` set (starts with `postgres://` or `postgresql://`) → Postgres via `psycopg` (v3). Otherwise SQLite at `MANA_DB_PATH`.
- `get_conn()` returns a small wrapper with the **same interface for both**: `conn.execute(sql, params=())` → cursor
  with `fetchone()/fetchall()`; `conn.commit()`, `conn.rollback()`, `conn.close()`. Usable with `contextlib.closing`.
  Callers always write SQLite-style `?` placeholders; the wrapper converts to `%s` for Postgres (escaping literal `%` → `%%`).
- Rows support **both** `row["col"]` and `row[0]` in both modes (sqlite3.Row already does; Postgres uses a custom row factory).
- `database.IntegrityError` = tuple of the sqlite3 and psycopg IntegrityError classes — routers catch this, not `sqlite3.IntegrityError`.
  After an IntegrityError on Postgres call `conn.rollback()` before using the connection again.
- `database.IS_POSTGRES: bool`.
- Separate DDL per dialect (Postgres: `INTEGER GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY`, `BYTEA`).
  `created_at` is `TEXT` in both, filled by the app: `database.now_text()` → `"YYYY-MM-DD HH:MM:SS"` UTC.
- New table:
  ```sql
  worker_photos (worker_id INTEGER PRIMARY KEY REFERENCES workers(id) ON DELETE CASCADE,
                 content_type TEXT NOT NULL, data BLOB/BYTEA NOT NULL, updated_at TEXT NOT NULL)
  ```
  `workers.photo_path` is **removed**; replaced by `photo_version TEXT` (NULL = no photo; set to a short random id on each upload, used for cache busting).
  `row_to_worker` → `photo_url = f"/api/workers/{id}/photo?v={photo_version}"` or `None`.
- `WORKER_SELECT` now gets ratings from a subquery join, so **callers no longer add GROUP BY**:
  `... LEFT JOIN (SELECT worker_id, AVG(rating) AS avg_rating, COUNT(*) AS review_count FROM reviews GROUP BY worker_id) rs ON rs.worker_id = w.id`
  Callers write `WORKER_SELECT + " WHERE ... ORDER BY ..."`. `row_to_worker` rounds avg to 1 decimal, 0.0 when NULL.
- Portable SQL rules for all routers: `?` placeholders only, never `?` inside string literals; `INSERT ... RETURNING id`
  instead of `lastrowid`; case-insensitive search with `LOWER(col) LIKE ? ESCAPE '\'` using `database.like_contains(text)`
  (escapes `%`, `_`, `\` and lower-cases); no `instr`, no `datetime('now')`, no SQLite-only functions; `LOWER(a) = LOWER(?)` for village match.
- Sample data: `seed_if_empty` runs only when env `MANA_SEED_SAMPLE` is `"1"` (default `"1"` locally; set `"0"` in production).
  Categories and the first admin are always ensured.
- `init_db()` is safe to run on every cold start (fast, idempotent). Dev migration: an old SQLite file with `photo_path`
  or `is_active` columns may be dropped & recreated.
- `UPLOAD_DIR` is removed (no disk writes).

### 9.3 Backend API changes
- Worker Registration Dev (`workers.py`): photo bytes stored in `worker_photos` (insert/replace) + `photo_version`;
  limit 2 MB; new `GET /api/workers/{id}/photo` → raw bytes with stored content type and
  `Cache-Control: public, max-age=31536000, immutable` (URL is versioned); 404 if none. Works for any approval status
  (admin needs to see pending photos) — photo bytes are not sensitive beyond what the admin approves.
  Use `database.IntegrityError`, `like_contains`, `RETURNING id`.
- Ratings Dev (`reviews.py`): portable SQL + `database.IntegrityError` + rollback; `now_text()` for created_at.
- Backend API Dev: `main.py` drop `/uploads` mount; `GET /api/health` → `{"status":"ok","database":"postgres"|"sqlite"}` after a `SELECT 1`
  (503 if the DB fails). `admin.py`: delete worker no longer touches files (cascade removes the photo);
  portable SQL. CORS: `MANA_CORS_ORIGINS` (comma list) **plus** optional `MANA_CORS_ORIGIN_REGEX` (e.g. `https://mana-services.*\.vercel\.app`
  for preview deploys). Never `*` with credentials. `backend/vercel.json` only if needed (Vercel auto-detects FastAPI);
  `backend/.python-version` → `3.12`; `.env.example` updated. Requirements: `fastapi`, `uvicorn`, `python-multipart`, `psycopg[binary]`
  (prod) and `requirements-dev.txt`: `pytest`, `httpx` (Orchestrator owns both files — already done).
- Frontend UI/UX: `frontend/vercel.json` with SPA rewrite (`/(.*)` → `/index.html`), `VITE_API_BASE_URL` = backend URL in production;
  `fileUrl` keeps prefixing API_BASE; service worker must also never cache `/api/` responses on the API origin.
- Worker Registration Dev (frontend): shrink photo to ≤ 800 px JPEG quality ~0.8 always (if decodable), client limit 2 MB.

### 9.4 Testing & QA
- pytest suite must run against **SQLite (default)** and **Postgres** when env `MANA_TEST_DATABASE_URL` is set.
- `backend/scripts/smoke_test.py <API_BASE_URL> [--admin-user u --admin-pass p]` (stdlib `urllib` only): health/db type,
  categories, villages, workers list, register a test worker with a tiny photo, fetch the photo, then (with admin creds)
  approve → visible → review → delete the test worker. Used after every deployment. Exit code 0/1.

### 9.5 Docs (Orchestrator)
`docs/DEPLOYMENT.md`: step-by-step free deployment (GitHub → Neon → Vercel backend → Vercel frontend → smoke test),
env var table, free-tier limits & caveats, backup (`pg_dump` free), rotating the admin password.

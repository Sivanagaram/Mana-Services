# Mana Services / మన సేవలు

A simple local home-services directory. Customers pick a service, pick their village,
and press **Call Now** to phone a worker. Workers register with a short form.
Customers can give 1–5 stars and a short review.

No payments, no bookings, no chat, no customer login.

## Run it (Windows)

You need two terminals.

**1. Backend (FastAPI + SQLite)** — runs on http://127.0.0.1:8010

```powershell
cd backend
py -m venv venv                      # first time only
venv\Scripts\python.exe -m pip install -r requirements.txt   # first time only
venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8010  #to run the backend
```

The database `backend/mana.db` is created on first start and filled with sample workers
and reviews. Delete the file to start fresh.

**2. Frontend (React + Vite)** — open http://localhost:5173

```powershell
cd frontend
npm install                          # first time only
npm run dev
```

## Pages

| Page | Address |
|---|---|
| Home | `/` |
| All Services | `/services` |
| Workers in a service | `/services/electrician` |
| Worker details | `/worker/1` |
| Register as worker | `/register` |
| Admin | `/admin` (a fresh database starts with `admin` / `admin123` — change it with `venv\Scripts\python.exe scripts\set_admin_password.py`, which keeps all data) |
| API docs (Swagger) | http://127.0.0.1:8010/docs |

New workers appear to customers only after the admin approves them.

**Change the admin password:** log in at `/admin` → tab **🔑 Password**. If you forgot it,
run `venv\Scripts\python.exe scripts\set_admin_password.py <username>` in `backend` (prints a new one).
After 10 wrong passwords from one device, login is blocked for 15 minutes (or restart the backend).
Settings are read from environment variables, see `backend/.env.example` and `frontend/.env.example`.

**Port 8010 busy?** Start the backend with another port (e.g. `--port 8020`) and, before `npm run dev`, run
`$env:MANA_BACKEND_URL = "http://127.0.0.1:8020"`. If 5173 is busy, Vite picks the next free port and prints it.

## Tests

```powershell
cd backend
venv\Scripts\python.exe -m pip install -r requirements-dev.txt   # first time only
venv\Scripts\python.exe -m pytest
```

## More

Architecture, API contract, database schema and coding standards: [docs/PLAN.md](docs/PLAN.md).

# Deploying Mana Services for free

> **Status: LIVE (Dec 2026).** App: https://mana-services.vercel.app · API: https://mana-services-api.vercel.app
>
> How it was set up (Vercel team "Let's Do It", Hobby plan):
> - Vercel project **mana-services-api**: root folder `backend`, FastAPI detected, entry `backend/index.py`.
> - Vercel project **mana-services**: root folder `frontend`, Vite.
> - Database: **Neon Free** (`free_v3`, Singapore `sin1`) added through Vercel → Integrations, which sets `DATABASE_URL` itself.
> - Both projects are connected to GitHub `Sivanagaram/Mana-Services`: every push to `main` redeploys.
> - Settings (Vercel → project → Settings → Environment Variables):
>   API: `MANA_SEED_SAMPLE=0`, `MANA_ADMIN_USERNAME`, `MANA_ADMIN_PASSWORD`, `MANA_CORS_ORIGINS=https://mana-services.vercel.app`,
>   `MANA_CORS_ORIGIN_REGEX`, `MANA_MAX_DB_MB=400`. Site: `VITE_API_BASE_URL=https://mana-services-api.vercel.app`.
> - The first admin is created from `MANA_ADMIN_*` only when the database has no admin; after that change the
>   password in the app (Admin → 🔑 Password).
> - **Cost rules:** [COST_RULES.md](COST_RULES.md). Never add a card; at free limits the app stops instead of paying.
>
> The manual steps below are kept for setting it up again from scratch.

Everything here uses **free plans only**. No credit card is needed, and nothing in the app
calls a paid API, AI model, SMS service or payment service.

| Part | Service | Free plan limits (check the provider's pricing page; they can change) |
|---|---|---|
| Code | GitHub | Free private or public repository |
| Database | [Neon](https://neon.tech) Postgres | 0.5 GB storage; sleeps when idle and wakes up in about a second |
| Backend (FastAPI) | [Vercel](https://vercel.com) Hobby | Serverless Python; 4.5 MB request limit |
| Frontend (React) | Vercel Hobby | Static site + global CDN |
| Profile photos | Stored **inside the Neon database** | Each photo is shrunk to about 50–150 KB in the browser, so 0.5 GB holds thousands |

> **Note:** Vercel's Hobby plan is meant for personal and non-commercial projects. A free
> community directory fits. If you later charge money or run it as a business, read Vercel's
> fair-use terms. Moving the backend to another free host only needs the same environment variables.

## 1. Put the code on GitHub

```powershell
cd "d:\work\Mana service"
git init
git add .
git commit -m "Mana Services"
# create an empty repo on github.com, then:
git remote add origin https://github.com/<you>/mana-services.git
git push -u origin main
```

`.gitignore` keeps out `venv/`, `node_modules/`, `mana.db`, `.env` and `dist/`.

## 2. Create the database (Neon)

1. Sign up at neon.tech (you can sign in with GitHub) and create a project, for example `mana-services`, in a region near India (e.g. Singapore).
2. Copy the **connection string**. It looks like
   `postgresql://user:password@ep-xxxx.ap-southeast-1.aws.neon.tech/neondb?sslmode=require`.
3. You don't need to create tables. The backend creates them the first time it starts.

## 3. Deploy the backend (Vercel)

1. On vercel.com, choose **Add New → Project** and import the GitHub repo.
2. Set **Root Directory** to `backend`. Vercel finds FastAPI from `requirements.txt` and `app/main.py`.
3. Add these **Environment Variables**:

| Name | Value |
|---|---|
| `DATABASE_URL` | the Neon connection string |
| `MANA_ADMIN_USERNAME` | your admin name (used only when the admin table is empty) |
| `MANA_ADMIN_PASSWORD` | a strong password (same note) |
| `MANA_SEED_SAMPLE` | `0` (no fake workers in production) |
| `MANA_CORS_ORIGINS` | your frontend address, e.g. `https://mana-services.vercel.app` (fill in after step 4, then redeploy) |
| `MANA_CORS_ORIGIN_REGEX` | optional, for preview deploys: `https://mana-services-.*\.vercel\.app` |

4. Deploy. Open `https://<backend>.vercel.app/api/health`. It should show
   `{"status":"ok","database":"postgres"}`. Swagger docs are at `/docs`.

## 4. Deploy the frontend (Vercel)

1. **Add New → Project** again, with the same repo, and **Root Directory** `frontend`. Vercel detects Vite.
2. Add the environment variable `VITE_API_BASE_URL` = `https://<backend>.vercel.app` (no trailing slash).
3. Deploy. Then put this frontend URL into the backend's `MANA_CORS_ORIGINS` and **redeploy the backend**.

## 5. Test the live site

```powershell
cd backend
venv\Scripts\python.exe scripts\smoke_test.py https://<backend>.vercel.app --admin-user <name> --admin-pass <password>
```

The script checks health and the database, categories, villages and the workers list. It then registers a test worker
with a photo, approves it, adds a review and deletes it again. It prints `ALL CHECKS PASSED` and exits 0 on success.

Then check by hand on a phone:
- Open the frontend URL and confirm the Telugu text shows correctly.
- Register a worker, approve it at `/admin`, find it in its service, and press **Call Now** to see the dialer open.
- Use the browser menu's **Add to Home screen** to install it as an app (PWA).

## Local development (unchanged)

Without `DATABASE_URL` the backend uses SQLite (`backend/mana.db`) with sample data, as described in the [README](../README.md).
To try Postgres locally, set `DATABASE_URL` before starting uvicorn.

## Keeping it running for free

- **Backups:** Neon keeps a short restore history on the free plan. For your own copy, use the free
  `pg_dump "<DATABASE_URL>" > backup.sql` now and then.
- **Change the admin password:** in the Neon SQL editor, delete the row (`DELETE FROM admins;`), set new
  `MANA_ADMIN_USERNAME` / `MANA_ADMIN_PASSWORD` in Vercel, then redeploy. The first request recreates the admin.
- **Storage use:** check the Neon dashboard. Each photo is about 100 KB, and deleting workers in Admin frees space.
- **No paid parts:** don't add SMS/OTP, maps APIs, AI services or paid storage. Calls happen through the phone's own dialer (`tel:` links).

## Environment variables (all)

| Var | Where | Default (local) |
|---|---|---|
| `DATABASE_URL` | backend | not set → SQLite |
| `MANA_DB_PATH` | backend (SQLite only) | `backend/mana.db` |
| `MANA_SEED_SAMPLE` | backend | `1` |
| `MANA_CORS_ORIGINS` | backend | `http://localhost:5173,http://127.0.0.1:5173` |
| `MANA_CORS_ORIGIN_REGEX` | backend | not set |
| `MANA_ADMIN_USERNAME` / `MANA_ADMIN_PASSWORD` | backend (first admin only) | `admin` / `admin123` |
| `VITE_API_BASE_URL` | frontend (build time) | empty → same origin via Vite proxy |

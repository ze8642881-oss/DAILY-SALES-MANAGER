# System Integration Guide

This document explains how the frontend, Vite dev server, Render Static Site, Flask API, ReportLab PDF engine, and MongoDB Atlas connect together.

## Architecture Overview

```text
Browser (Phone / PC)
   │  HTTPS
   ▼
Render Static Site (dist/)  [Local dev: Vite dev server on :5173]
   │  rewrite: /api/*  ──proxy──►  Render Web Service (Flask + gunicorn) [Local: :5000]
   │                                    │  pymongo (mongodb+srv, TLS)
   │                                    ▼
   │                              MongoDB Atlas (M0)
   │                                    │
   │                        ReportLab builds A4 PDF in memory
   ▼                                    │
PDF bytes returned to browser  ◄────────┘  (never saved on server)
```

## Component Connections

1. **React ↔ Vite Proxy (Local Development):**
   - `frontend/src/api/client.js` calls relative paths under `VITE_API_BASE_URL` (default `/api`) with `credentials: 'include'`.
   - `frontend/vite.config.js` proxies `/api` requests to `http://localhost:5000`, making the browser see a single origin (`localhost:5173`).
2. **React ↔ Render Static Site Rewrite (Production):**
   - `render.yaml` defines two Static Site rewrite rules in order:
     1. `/api/*` → `https://daily-sales-manager-api.onrender.com/api/*`
     2. `/*` → `/index.html` (SPA fallback)
   - Because `/api/*` stays on the Static Site origin, session cookies (`SameSite=Lax; HttpOnly; Secure`) work without third-party cookie blocking or CORS preflights.
3. **Flask ↔ MongoDB Atlas (`pymongo`):**
   - `backend/app/db.py` creates a `MongoClient(MONGODB_URI)` and selects `MONGODB_DB`.
   - `ensure_indexes(db)` runs idempotently at app startup to enforce unique `users.username`, `products.name_lower`, `daily_sessions.business_date`, and `(session_id, client_request_id)` on `purchases`.
   - `cleanup.py` uses a MongoDB transaction (`client.start_session()` + `start_transaction()`) when deleting `purchases` + `daily_sessions` and updating `app_state`.
4. **ReportLab Inside Flask:**
   - `backend/app/pdf/report.py` registers `NotoSans-Regular.ttf` and `NotoSans-Bold.ttf` from `backend/app/assets/fonts/` and writes the A4 PDF to a `BytesIO` buffer.
   - `POST /api/day/submit` generates the PDF *before* flipping `daily_sessions.status` from `OPEN` to `SUBMITTED`.
5. **Git → Render Auto-Deploy:**
   - `render.yaml` sets `autoDeploy: true` for both services, so pushing to `main` rebuilds and redeploys both backend and frontend automatically.

## Environment Variable Reference

### Backend (`backend/.env`)

| Variable | Example / Default | Purpose |
|---|---|---|
| `MONGODB_URI` | `mongodb+srv://...` | MongoDB Atlas connection string (secret) |
| `MONGODB_DB` | `dsm_dev` / `dsm_prod` | Database name (keep dev and prod separate) |
| `SECRET_KEY` | Random 64-hex string | Signs Flask session cookies; production boot rejects placeholder values |
| `APP_ENV` | `development` / `production` | Enables strict `SECRET_KEY` guard in production |
| `SESSION_COOKIE_SECURE` | `false` (dev) / `true` (prod) | Requires HTTPS for session cookie in production |
| `SHOP_TIMEZONE` | `Asia/Kolkata` | Timezone used for `business_date` (`YYYY-MM-DD`) and midnight rollover |
| `FRONTEND_ORIGIN` | `""` | Reserved for the optional `flask-cors` fallback only |
| `RATELIMIT_STORAGE_URI` | `memory://` | Storage backend for `Flask-Limiter` |

### Frontend (`frontend/.env`)

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `/api` | Base URL for API calls |

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| Logged out immediately after login / `401` on every request | Session cookie blocked or `SESSION_COOKIE_SECURE=true` over HTTP | In local dev (`http://`), set `SESSION_COOKIE_SECURE=false`. In production, ensure the Render Static Site `/api/*` rewrite rule is listed **before** `/* → /index.html`. If rewrite is unavailable, use the `flask-cors` + `SameSite=None; Secure` fallback documented in `DEPLOYMENT.md`. |
| `ServerSelectionTimeoutError` / DB connection failed on Render | MongoDB Atlas IP Allow List missing `0.0.0.0/0` or wrong password | Add `0.0.0.0/0` in Atlas Network Access and verify URL-encoded special characters in `MONGODB_URI`. |
| First page load hangs for 30–60 seconds | Render Free Web Service woke up from sleep | Wait up to ~1 minute; the UI displays `"Starting up, please wait a moment…"`. |
| `₹` renders as a missing box (`□`) in PDF | Built-in Helvetica used instead of Noto Sans | Ensure `backend/app/assets/fonts/NotoSans-Regular.ttf` and `NotoSans-Bold.ttf` are committed and registered by `ensure_fonts_registered()`. |
| `400 INVALID_CONTENT_TYPE` on `POST`/`DELETE` | Request missing `Content-Type: application/json` | Always use `apiRequest` / `apiRequestBlob` in `frontend/src/api/client.js`, or pass `-H "Content-Type: application/json"` with an explicit JSON body (`{}`). |

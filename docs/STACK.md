# Technology Stack

This document records the exact technologies and pinned versions used to build **Daily Sales Manager**, why each was selected, and the free-tier limits to keep in mind.

## Stack Overview

| Layer | Choice | Version Used | Role in Project |
|---|---|---|---|
| Development environment | **Antigravity** | — | Agentic IDE used to plan, write, run, and verify the project |
| Frontend framework | **React** (`react`, `react-dom`) | `19.3.1` | Function-component + hook UI across all 6 pages |
| Frontend routing | **React Router** (`react-router-dom`) | `7.18.7` | Client-side routing (`/login`, `/`, `/products`, `/purchases/new`, `/submit`, `/report`) |
| Frontend tooling | **Vite** (`vite`, `@vitejs/plugin-react`) | `8.4.1` / `6.3.1` | Local dev server, `/api` dev proxy, and production static bundle (`dist/`) |
| Styling | **Tailwind CSS** (`tailwindcss`, `@tailwindcss/vite`) | `4.3.5` | High-contrast, large-target responsive UI |
| Backend runtime | **Python** | `3.14.6` | Backend runtime |
| Backend framework | **Flask** | `3.1.3` | REST API, session auth, validation, calculations, and PDF delivery |
| Rate limiting | **Flask-Limiter** | `4.1.1` | Login brute-force protection (`10 per minute` per IP) |
| WSGI server | **gunicorn** | `27.0.1` | Production HTTP worker server on Render |
| Database driver | **PyMongo** (`pymongo`, `dnspython`) | `4.20.2` / `2.9.2` | Connection to MongoDB Atlas via `mongodb+srv://` |
| Cloud database | **MongoDB Atlas** | M0 Free Tier | Persistent document store (`users`, `products`, `daily_sessions`, `purchases`, `app_state`) |
| PDF generation | **ReportLab** (`reportlab`, `pillow`) | `5.1.3` / `13.0.0` | In-memory A4 PDF generation with bundled Noto Sans (`₹` glyph support) |
| Password hashing | **Werkzeug** | `3.1.9` | `generate_password_hash` / `check_password_hash` |
| Environment loading | **python-dotenv** | `1.2.4` | Loads `.env` in local development |
| Timezone data | **tzdata** | `2026.6` | Ensures `zoneinfo.ZoneInfo("Asia/Kolkata")` works consistently on Windows and Linux |
| Automated testing | **pytest** + **mongomock** | `9.2.0` / `4.3.0` | Backend unit and API integration tests |
| Frontend hosting | **Render Static Site** | Free Tier | Serves `dist/`, SPA fallback, and `/api/*` proxy rewrite |
| Backend hosting | **Render Web Service** | Free Tier | Runs `gunicorn wsgi:app` over HTTPS |
| Version control | **Git + GitHub** | — | Source of truth and auto-deploy trigger for Render |

## Why This Stack Fits

- **Zero-cost hosting:** MongoDB Atlas M0 (512 MB), Render Static Site, and Render Free Web Service cost nothing to run.
- **Small, document-friendly data:** One active day's purchases, a product catalog, and one user document fit naturally into MongoDB collections, and daily cleanup keeps storage minimal.
- **Server-side in-memory PDFs:** ReportLab builds clean A4 bills in memory (`BytesIO`) without requiring headless Chromium or ephemeral server disk storage.
- **Minimal frontend footprint:** Plain React hooks + a thin `fetch` wrapper keep bundle size small (~93 KB gzipped) with no state-management library overhead.

## Free-Tier Limits & Caveats

- **Render Free Web Service cold starts:** Spins down after ~15 minutes of inactivity. The first request after sleep can take up to ~60 seconds; the frontend displays `"Starting up, please wait a moment…"` if any request takes longer than 2.5 seconds.
- **Render ephemeral disk:** Local files on the web service are wiped on restart/redeploy. All business state lives in MongoDB Atlas, and PDFs are streamed directly from memory to the browser without being saved on the server.
- **MongoDB Atlas M0:** 512 MB storage limit and **no automated cloud backups**. See [`backend/scripts/backup.md`](../backend/scripts/backup.md) for manual `mongodump` instructions.

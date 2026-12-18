# Deployment Guide (MongoDB Atlas + GitHub + Render)

This guide covers deploying **Daily Sales Manager** on free tiers using **MongoDB Atlas (M0)**, **GitHub**, and **Render** (Blueprint [`render.yaml`](../render.yaml)).

---

## 1. MongoDB Atlas Setup (Free M0)

1. Create a free **M0** cluster in [MongoDB Atlas](https://www.mongodb.com/cloud/atlas).
2. Under **Database Access**, create a database user with **Read and write to any database** (or scoped to `dsm_dev` and `dsm_prod`) and a strong random password.
3. Under **Network Access**, add `0.0.0.0/0` to the IP Access List.
   - *Why:* Render's free web service tier does not provide static outbound IP addresses.
   - *Compensating controls:* Use a strong, unique database password, TLS (`mongodb+srv://`), and never commit `MONGODB_URI` to Git.
4. Copy the `mongodb+srv://` connection string for use in Render environment variables.
5. Use separate database names for development (`dsm_dev`) and production (`dsm_prod`).
6. Indexes (`users.username`, `products.name_lower`, `daily_sessions.business_date`, `purchases.(session_id, created_at)`, and `purchases.(session_id, client_request_id)`) are created automatically and idempotently at app startup by `ensure_indexes()`.

---

## 2. GitHub Repository Setup

1. Create a GitHub repository and push the `master` / `main` branch:
   ```bash
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git branch -M main
   git push -u origin main
   ```
2. Confirm no `.env` files or secrets exist in Git (`git status` should never show `.env`).

---

## 3. Render Deployment (Blueprint or Manual)

The repository root includes [`render.yaml`](../render.yaml) defining both services:

### Option A: Deploy via Render Blueprint
1. In the Render dashboard, choose **New → Blueprint** and connect your GitHub repository.
2. When prompted for `MONGODB_URI`, paste your MongoDB Atlas `mongodb+srv://...` URI.
3. After the backend service (`daily-sales-manager-api`) is created, verify its exact `.onrender.com` hostname in Render. If Render appended a random suffix to the backend URL, update the `/api/*` rewrite destination on the Static Site (`daily-sales-manager-web`) to match `https://<actual-backend-service>.onrender.com/api/*`.

### Option B: Manual Service Setup
1. **Backend — Render Web Service (Python, Free):**
   - **Root Directory:** `backend`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn wsgi:app --workers 2 --timeout 60`
   - **Health Check Path:** `/api/health`
   - **Auto-Deploy:** `Yes` (on push to `main`)
   - **Environment Variables:**
     - `MONGODB_URI`: `mongodb+srv://...`
     - `MONGODB_DB`: `dsm_prod`
     - `SECRET_KEY`: long random string (e.g. `python -c "import secrets; print(secrets.token_hex(32))"`)
     - `APP_ENV`: `production`
     - `SESSION_COOKIE_SECURE`: `true`
     - `SHOP_TIMEZONE`: `Asia/Kolkata`
     - `FRONTEND_ORIGIN`: leave empty when using same-origin `/api/*` rewrites

2. **Frontend — Render Static Site (Free):**
   - **Root Directory:** `frontend`
   - **Build Command:** `npm install && npm run build`
   - **Publish Directory:** `dist`
   - **Auto-Deploy:** `Yes` (on push to `main`)
   - **Environment Variables:**
     - `VITE_API_BASE_URL`: `/api`
   - **Redirect/Rewrite Rules (exact order matters):**
     1. **Source:** `/api/*` → **Destination:** `https://<backend-service>.onrender.com/api/*` → **Action:** `Rewrite`
     2. **Source:** `/*` → **Destination:** `/index.html` → **Action:** `Rewrite`

> **Same-origin cookie strategy:** Because `/api/*` is rewritten on the Static Site domain, the browser sends session cookies to the same origin, avoiding third-party cookie blocking and CORS preflight issues.
>
> **Fallback (only if proxy rewrites are unavailable):** Install and configure `flask-cors` allowing only `FRONTEND_ORIGIN` with `supports_credentials=True`, and set `SESSION_COOKIE_SAMESITE="None"` with `SESSION_COOKIE_SECURE=True`. Do not enable this fallback when using the Render `/api/*` rewrite.

---

## 4. Create the Single Production User

Never create a public signup endpoint. Create the shop assistant's account once via CLI:

- **If Render Shell is available** on the backend service:
  ```bash
  flask --app wsgi create-user
  ```
- **Or from your local machine** temporarily pointing `MONGODB_URI` and `MONGODB_DB` to production in your shell only (do not write production credentials into `.env`):
  ```powershell
  cd backend
  $env:MONGODB_URI="mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority"
  $env:MONGODB_DB="dsm_prod"
  $env:SECRET_KEY="temporary-cli-secret"
  .\.venv\Scripts\flask.exe --app wsgi create-user
  ```

---

## 5. Production Smoke-Test Checklist

Run these checks on your live Static Site URL after deployment:

1. Open `https://<frontend-service>.onrender.com/api/health` and confirm `{"status":"ok"}` (may take up to ~60 seconds if the free Render web service was asleep).
2. Log in with an incorrect password → verify `"Incorrect username or password."`.
3. Log in with the production account → confirm redirect to Dashboard with today's IST date (`DD-MM-YYYY`).
4. Add a test product under **Manage Products**, record a test Cash purchase, reload the page, and confirm the purchase persists.
5. Delete the test purchase (with confirmation modal) and test product if you want a clean catalog before opening.
6. Test full End-of-Day flow (**Submit Day** → **Generate Bill** → **Download PDF**), verify the `₹` symbol renders properly on the A4 PDF, and confirm the Dashboard transitions to `"Today's sales have already been submitted."`.

---

## 6. Backups & Free-Tier Caveats

- **Render Free Web Service:** Sleeps after ~15 minutes of inactivity; the first request after sleep can take up to ~1 minute (the UI displays `"Starting up, please wait a moment…"`).
- **MongoDB Atlas M0:** Limited to 512 MB storage and has **no automated backups**. See [`backend/scripts/backup.md`](../backend/scripts/backup.md) for manual `mongodump` instructions.

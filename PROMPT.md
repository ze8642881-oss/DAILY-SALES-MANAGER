# ANTIGRAVITY PROMPT — Build "Daily Sales Manager"

> **How to use:** Attach `SRS.md` (the full Daily Sales Manager specification) to the Antigravity workspace, then paste everything below this line into the agent. Start in **Planning mode**, review the implementation plan it produces, then let it execute phase by phase.

---

## 1. Your role and mission

You are a senior full-stack engineer. Build **Daily Sales Manager**: a cloud-hosted, single-user web app that a shop assistant uses to record customer purchases through the day (Cash or GPay), auto-calculate sales and cash balances, and finish the day by generating a printable **A4 PDF daily sales report**.

The user is a shop assistant with **limited experience using digital apps**. Simplicity, large buttons, minimal typing and protection from accidental actions matter more than visual sophistication. Hosting must run on **free tiers**.

The full requirements are in the attached `SRS.md`. This prompt adds the final technology stack, architecture, integration guide, API contract, workflows and build plan.

## 2. How you must work

1. **Plan first.** Produce an implementation plan covering the phases in section 15. Wait for review if the environment allows it.
2. **Build in phases** (section 15). After each phase, run the app/tests and verify before moving on.
3. **Use the latest stable versions** of every library and pin them (`package.json` lockfile, `requirements.txt` with exact versions).
4. **Commit often** with clear messages (`feat:`, `fix:`, `docs:`, `chore:`) once Git is initialised.
5. **Never commit secrets.** Provide `.env.example` files only.
6. **Do not add features outside the MVP.** The SRS lists excluded features (inventory, analytics, multi-user, history dashboard, and so on). Do not build them.
7. **Test the money logic and the day state machine** with automated tests. Verify the UI in the browser (Antigravity's browser tooling) at phone width and desktop width.
8. When something in this prompt is ambiguous, pick the simplest option consistent with the SRS and **record the decision** in `docs/DECISIONS.md`.

## 3. Source of truth and precedence

1. `SRS.md` defines behaviour, rules, validation, wording of messages and PDF content.
2. This prompt defines the **technology stack and architecture**.
3. **Where they conflict, this prompt wins on technology only.** The SRS suggests SQLite/PostgreSQL and SQL-style tables. Use **MongoDB Atlas** instead, with the collections in section 6. Behaviour stays exactly as in the SRS.

---

## 4. TECHNOLOGY STACK DOCUMENTATION

| Layer | Choice | Role in this project |
|---|---|---|
| Development environment | **Antigravity** | Agentic IDE used to plan, write, run and test the project |
| Frontend framework | **React** (function components + hooks) | All UI: login, dashboard, products, purchase form, end-of-day form, PDF page |
| Frontend tooling | **Vite** | Dev server, HMR, production build to `dist/`, dev proxy to the backend |
| Styling | **Tailwind CSS** (plus small custom CSS where needed) | Large, high-contrast, responsive UI with consistent spacing |
| Routing | `react-router-dom` | The 6 pages in the SRS |
| Backend | **Python Flask** | REST API, auth, business rules, calculations, PDF generation |
| WSGI server | **gunicorn** | Production server on Render |
| API style | **REST over JSON** (PDF endpoints return `application/pdf`) | Frontend and backend communication |
| Database | **MongoDB** | Document store for users, products, the current day session, and purchases |
| Cloud database | **MongoDB Atlas** (free M0 cluster) | Persistent hosted database. Render's disk is ephemeral, so nothing is stored there |
| Driver | `pymongo[srv]` | Flask to Atlas connection (`mongodb+srv://` URI) |
| PDF generation | **ReportLab** | Server-side A4 PDF |
| Password hashing | Werkzeug `generate_password_hash` / `check_password_hash` | Secure single-user credential storage |
| Frontend hosting | **Render Static Site** (or an eligible alternative) | Serves the built React app, SPA fallback, `/api` proxy rewrite |
| Backend hosting | **Render Web Service** | Runs Flask with gunicorn, HTTPS included |
| Version control | **Git + GitHub** | Source of truth; Render auto-deploys from `main` |

Backend dependencies: `Flask`, `pymongo[srv]`, `gunicorn`, `reportlab`, `python-dotenv`, `Flask-Limiter` (login rate-limit), `pytest`, `mongomock` (unit tests).
Frontend dependencies: `react`, `react-dom`, `react-router-dom`, `tailwindcss` (with its Vite plugin or PostCSS setup, whichever is current). Keep the dependency list small. Do not add a state-management library; use a thin `fetch` wrapper plus hooks.

### Why this stack fits (keep in `docs/STACK.md`)
- **Free-tier friendly:** Atlas M0 (512 MB), Render static site and free web service cost nothing.
- **Small data:** one open day's purchases plus a product list is tiny, and Mongo documents suit it.
- **Python-side PDFs:** ReportLab produces precise A4 layouts without a headless browser.
- **Free-tier caveats to document:** the Render free web service **sleeps after inactivity**, so the first request can take up to about a minute (the UI must show a friendly "Starting up, please wait…" state). Atlas M0 has **no automated backups**, so see section 13.

---

## 5. ARCHITECTURE AND INTEGRATION GUIDE

### 5.1 Architecture

```text
 Browser (phone/PC)
      │  HTTPS
      ▼
 Render Static Site  ── serves React build (dist/)
      │  rewrite:  /api/*  ──proxy──►  Render Web Service (Flask + gunicorn)
      │                                      │  pymongo (mongodb+srv, TLS)
      │                                      ▼
      │                                MongoDB Atlas (M0)
      │                                      │
      │                          ReportLab builds PDF in memory
      ▼                                      │
 PDF bytes returned to browser  ◄────────────┘   (never stored on server)
```

### 5.2 Same-origin strategy (important)
`*.onrender.com` frontends and backends are **different sites**, so cookies from the backend would be blocked as third-party by browsers. Avoid the problem:

- **Primary approach:** on the Static Site, configure Render **rewrite rules** in this order:
  1. `/api/*` → `https://<backend-service>.onrender.com/api/*` (rewrite/proxy, status 200)
  2. `/*` → `/index.html` (SPA fallback, rewrite)
  The browser then talks only to its own origin, so there is **no CORS and no cross-site cookie problem**. The frontend always calls relative URLs like `/api/products`.
- **Local dev:** Vite `server.proxy` forwards `/api` to `http://localhost:5000`, which behaves the same way.
- **Fallback (document it, do not enable by default):** if the proxy rewrite is unavailable, deploy with `flask-cors` allowing only `FRONTEND_ORIGIN`, `credentials: 'include'`, and session cookie `SameSite=None; Secure`.

### 5.3 Authentication integration
- Flask signed **session cookie**: `HttpOnly`, `Secure` (in production), `SameSite=Lax`, permanent session lifetime 30 days.
- Every `/api/*` route except `/api/health` and `/api/auth/login` requires a valid session (decorator `@login_required`).
- On a `401`, the frontend clears its state and redirects to `/login` with the message "Your session has expired. Please log in again."
- Only POST/DELETE endpoints with `Content-Type: application/json` are accepted for mutations (a basic CSRF mitigation on top of `SameSite=Lax`).
- The single user is created by a **CLI command**, never a web page: `flask --app wsgi create-user` (prompts for username/password, hashes, upserts; refuses to create a second user).

### 5.4 Environment variables

Backend (`backend/.env.example`):
```text
MONGODB_URI=mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
MONGODB_DB=dsm_dev            # use dsm_prod in production
SECRET_KEY=change-me          # long random string
APP_ENV=development           # development | production
SESSION_COOKIE_SECURE=false   # true in production
SHOP_TIMEZONE=Asia/Kolkata
FRONTEND_ORIGIN=              # only used for the CORS fallback
```
Frontend (`frontend/.env.example`):
```text
VITE_API_BASE_URL=/api
```

### 5.5 Repository layout

```text
daily-sales-manager/
├─ README.md
├─ render.yaml                 # Render Blueprint (both services)
├─ .gitignore
├─ docs/
│  ├─ STACK.md  INTEGRATION.md  WORKFLOWS.md  USER_GUIDE.md
│  ├─ API.md  DEPLOYMENT.md  DECISIONS.md
├─ backend/
│  ├─ wsgi.py                  # exposes `app`; registers CLI commands
│  ├─ requirements.txt
│  ├─ .env.example
│  ├─ app/
│  │  ├─ __init__.py           # create_app(), config, error handlers
│  │  ├─ config.py   db.py   auth.py
│  │  ├─ routes/   auth.py  products.py  day.py  purchases.py  health.py
│  │  ├─ services/ money.py  calculations.py  day_state.py  cleanup.py
│  │  ├─ pdf/      report.py
│  │  └─ assets/fonts/         # NotoSans-Regular.ttf, NotoSans-Bold.ttf (OFL licence), needed for the ₹ glyph
│  └─ tests/
└─ frontend/
   ├─ index.html  vite.config.js  package.json  .env.example
   └─ src/
      ├─ main.jsx  App.jsx  index.css
      ├─ api/client.js         # fetch wrapper: JSON, 401 handling, friendly errors
      ├─ utils/money.js        # paise <-> ₹ formatting, en-IN grouping
      ├─ hooks/                # useDay, useProducts, useAuth
      ├─ components/           # BigButton, ConfirmModal, Toast, PaymentToggle, QuantityStepper, SummaryCards, PurchaseTable, Banner
      └─ pages/                # Login, Dashboard, ManageProducts, AddPurchase, EndOfDay, ReportPage
```

### 5.6 Local setup (put the verified commands in `README.md`)
```text
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # fill MONGODB_URI, SECRET_KEY
flask --app wsgi create-user
flask --app wsgi run --port 5000

# Frontend (second terminal)
cd frontend
npm install
cp .env.example .env
npm run dev                                           # Vite proxies /api -> localhost:5000
```

### 5.7 MongoDB Atlas setup (document in `docs/DEPLOYMENT.md`)
1. Create a free **M0** cluster.
2. Create a database user with read/write on the app database only, using a strong password.
3. Network Access: Render's free tier has no static outbound IP, so allow `0.0.0.0/0`. **Compensate** with a strong DB password and a least-privilege DB user.
4. Copy the `mongodb+srv://` connection string into the `MONGODB_URI` environment variable on Render (never into Git).
5. Use separate databases for dev (`dsm_dev`) and prod (`dsm_prod`).
6. Indexes are created automatically at app startup (`ensure_indexes()`), idempotently.

### 5.8 Render + GitHub deployment (document in `docs/DEPLOYMENT.md` and encode in `render.yaml`)
1. Push the repo to GitHub (`main` = production).
2. **Backend, Render Web Service:** root dir `backend`; build `pip install -r requirements.txt`; start `gunicorn wsgi:app --workers 2 --timeout 60`; health check path `/api/health`. Env vars from 5.4 (`APP_ENV=production`, `SESSION_COOKIE_SECURE=true`).
3. **Frontend, Render Static Site:** root dir `frontend`; build `npm install && npm run build`; publish dir `dist`; add the two rewrite rules from 5.2 (the `/api/*` rule first).
4. Enable auto-deploy on push to `main`.
5. Run `create-user` once against production, using Render's shell if available, or locally with the production `MONGODB_URI` set temporarily in the shell only.
6. Smoke-test the checklist in section 14 on the live URL.

---

## 6. DATA MODEL (MongoDB)

All money is stored as **integer paise** (₹50.25 → `5025`). Never use floats. Dates are stored as `YYYY-MM-DD` strings in the shop timezone (`Asia/Kolkata`).

**`users`**
```text
{ _id, username, password_hash, created_at }          unique index: username (only one document allowed)
```
**`products`**
```text
{ _id, name, name_lower, price_paise, created_at }    unique index: name_lower
```
**`daily_sessions`** (at most **one** document exists at any time)
```text
{ _id, business_date, status: "OPEN" | "SUBMITTED",
  opening_cash_paise, opening_cash_paid_paise (nullable), closing_cash_paid_paise (nullable),
  totals: { sale, gpay, cash_sales, opening_balance, cash, total, closing_balance },   // paise, written at submit
  submitted_at, created_at }                           unique index: business_date
```
**`purchases`**
```text
{ _id, session_id, client_request_id, product_id (nullable),
  product_name_snapshot, unit_price_snapshot_paise, quantity,
  payment_method: "CASH" | "GPAY", total_paise, created_at }
                                                       indexes: (session_id, created_at); unique (session_id, client_request_id)
```
**`app_state`** (single document, `_id: "state"`)
```text
{ last_completed_date: "YYYY-MM-DD", completed_at }    // the minimal state kept after cleanup to block duplicate submission
```

Rules:
- Purchases store **snapshots** of product name and price, so deleting or editing a product never changes recorded purchases.
- No history is kept. After a day is completed, the session and its purchases are deleted; only `app_state.last_completed_date` remains.

---

## 7. BUSINESS LOGIC

### 7.1 Money handling
- Backend `money.py`: parse user rupee input with `Decimal`, reject more than 2 decimal places, reject negatives, and convert to paise. Sanity limits: price ≤ ₹1,00,000; quantity is an **integer** from 1 to 9999; cash amounts ≤ ₹1,00,00,000.
- Frontend `money.js`: format paise as `₹1,23,456.50` using `Intl.NumberFormat('en-IN')`. Show whole-rupee amounts without decimals (`₹5,000`).
- The browser may display live previews, but the **backend always recomputes** every figure and ignores client-sent totals.

### 7.2 Formulas (from SRS sections 5, 6 and 7)
```text
purchase_total   = unit_price × quantity
cash_sales       = Σ purchase_total where payment = CASH
gpay_sales       = Σ purchase_total where payment = GPAY
sale             = cash_sales + gpay_sales

opening_balance  = opening_cash − (opening_cash_paid or 0)
cash             = opening_balance + cash_sales
total            = opening_balance + sale
closing_balance  = cash − (closing_cash_paid or 0)
```
Validation: all amounts ≥ 0; `opening_cash_paid ≤ opening_cash`; `closing_cash_paid ≤ cash`; opening cash is required (0 is allowed). Opening and closing payments are independent and optional.

**Mandatory test fixture** (it matches the SRS example): opening cash 5000, opening paid 1000, cash sales 5000, GPay sales 3000, closing paid 2000 gives opening balance **4000**, sale **8000**, cash **9000**, total **12000**, GPay **3000**, closing balance **7000**.

### 7.3 Day state machine (`day_state.py`)
`today` = current date in `SHOP_TIMEZONE` (use `zoneinfo`, never server-local time). `GET /api/day/current` resolves state in this order:

1. If a `daily_sessions` doc exists:
   - `status == SUBMITTED` → **`REPORT_PENDING`** (PDF was generated but cleanup is not yet acknowledged; the user can re-download).
   - `status == OPEN` and `business_date < today` → **`UNFINISHED_PREVIOUS_DAY`**.
   - `status == OPEN` and `business_date == today` → **`OPEN`**.
2. If no session exists:
   - `app_state.last_completed_date == today` → **`ALREADY_COMPLETED`** (read-only empty dashboard, "Today's sales have already been submitted.").
   - otherwise → create today's session with an atomic upsert on `business_date`, then **`OPEN`**.

Enforcement:
- `UNFINISHED_PREVIOUS_DAY`: show the SRS 9.3 warning. **Add Purchase is disabled** so days never mix. Deleting that day's purchases and **Submit Day** are allowed, so the user can finish it. The PDF shows the **previous day's date**.
- `REPORT_PENDING` and `ALREADY_COMPLETED`: all purchase add/delete endpoints return `409 DAY_LOCKED`.
- Previous-day data is **never** auto-discarded.

---

## 8. REST API CONTRACT

Base path `/api`. JSON in and out. Errors always use this shape, with a **plain-language** `message` suitable for the shop assistant:
```json
{ "error": { "code": "PRICE_INVALID", "message": "Please enter a price greater than zero." } }
```
Status codes: `400` validation, `401` not logged in, `404` not found, `409` conflict or locked, `500` unexpected. A global error handler hides stack traces.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Health check, no auth, no DB write |
| POST | `/auth/login` | `{username,password}` → sets session cookie |
| POST | `/auth/logout` | Clears the session |
| GET | `/auth/me` | Returns `{username}` or `401` |
| GET | `/products` | List products, sorted by name |
| POST | `/products` | `{name, price}` → create (case-insensitive duplicate check → `409 PRODUCT_DUPLICATE`) |
| DELETE | `/products/<id>` | Delete (purchases untouched) |
| GET | `/day/current` | `{state, today, business_date, summary{total,cash,gpay,count}, purchases[], session{...}}` |
| POST | `/purchases` | `{product_id, quantity, payment_method, client_request_id}` → server reads the price, snapshots the name and price, computes the total. A repeated `client_request_id` returns the existing purchase (no duplicate) |
| DELETE | `/purchases/<id>` | Delete one purchase (only while the session is `OPEN`) |
| POST | `/day/reconcile-preview` | `{opening_cash, opening_cash_paid?, closing_cash_paid?}` → server-computed breakdown, or validation errors. **Writes nothing** |
| POST | `/day/submit` | Same body. Validate → compute → **generate the PDF in memory** → atomically flip `OPEN→SUBMITTED` and store totals → return the PDF (`application/pdf`). If PDF generation fails, nothing changes and the session stays `OPEN` so the user can retry. A second call returns `409 ALREADY_SUBMITTED` |
| GET | `/day/report.pdf` | Regenerate the PDF from stored data while `SUBMITTED` (re-download after reload or network loss) |
| POST | `/day/complete` | Only valid when `SUBMITTED`: in one MongoDB transaction delete the session's purchases and the session, and upsert `app_state.last_completed_date`. Returns `{ok:true}` |

The atomic submit uses a filtered update (`{_id, status:"OPEN"}`); if no document matches, return `409`. This prevents double submission.

---

## 9. FRONTEND SPECIFICATION

### 9.1 UX rules (the user is a beginner, so be strict about these)
- Base font **≥ 18 px**; buttons **≥ 56 px tall** with full-width touch targets on mobile; high-contrast light theme; plain labels such as "Add Purchase", "Submit Day", never jargon.
- One primary action per screen. **Submit Day is visually distinct** (e.g. solid green or orange, separated from the other buttons).
- **Cash** and **GPay** are two big toggle buttons with distinct colours and icons. No default selection, so the user must choose (error if none: "Please choose Cash or GPay.").
- Quantity has `−` / `+` buttons and a numeric field, default 1, minimum 1.
- Product picker: large searchable list or dropdown. After selecting, the **price and live total** (`₹50 × 3 = ₹150`) are shown clearly.
- Success toasts ("Purchase saved.", "Product saved."), error banners in simple language, and loading states on every button (disable it while saving to prevent double taps).
- Do **not** use `window.confirm`. Use a custom `ConfirmModal` with big Cancel/Confirm buttons.
- On network failure while saving, keep the form filled, show "Could not save. Please check your internet and try again." and allow retry (the `client_request_id` makes retries safe).
- If the API is slow (cold start), show "Starting up, please wait a moment…".
- All state comes from the API. **Do not use `localStorage`** for purchases or day data.

### 9.2 Pages (exactly the 6 in the SRS)
1. **Login**: username, password, Login button only. Error: "Incorrect username or password."
2. **Dashboard** (`/`): header (app name, today's date as `DD-MM-YYYY`, Logout); four summary cards (Total Sales, Cash, GPay, Entries); purchase table (Product, Price, Qty, Payment, Amount, Delete) that becomes a card list on mobile; three big buttons: **Add Purchase**, **Manage Products**, **Submit Day**; state banners for `UNFINISHED_PREVIOUS_DAY`, `REPORT_PENDING` (button "Download Report") and `ALREADY_COMPLETED`.
3. **Manage Products** (`/products`): Add form (name, price, Save), list with Delete, duplicate/invalid validation.
4. **Add Purchase** (`/purchases/new`): product, price (read-only), quantity, payment toggle, Add. After save: toast, reset the form, and keep the user ready for the next customer. Provide a clear "Back to Dashboard" button.
5. **End-of-Day** (`/submit`): first the confirmation modal (exact SRS 7.1 text, buttons Cancel / Continue). Then a form with three sections, with automatic fields shown as read-only values:
   - **A. Opening**: Opening Cash (required), checkbox "I gave cash to the owner at the start of the day" → reveals Opening Cash Paid; read-only **Opening Balance**.
   - **B. Sales** (read-only): Sale, GPay, Cash, Total.
   - **C. Closing**: checkbox "I gave cash to the owner at the end of the day" → reveals Closing Cash Paid; read-only **Closing Balance**.
   - Calculations update live (via local math, confirmed by `/day/reconcile-preview`). Button **Generate Bill**.
6. **PDF Report** (`/report`): shows the PDF in an `<iframe>` from a Blob URL, plus **Download PDF**, **Print**, and a "Finished" state. Triggering **Download PDF** successfully calls `POST /day/complete` (cleanup), then shows "Report saved to your device. Today's work is complete." Warn before leaving the page if the PDF has not been downloaded yet.

### 9.3 Exact messages (use the SRS wording verbatim for these)
- Delete product: "Are you sure you want to delete this product?"
- Delete purchase: "Are you sure you want to delete this purchase? This action cannot be undone."
- Submit day: the full text in SRS 7.1.
- Previous day not submitted: the full text in SRS 9.3.

---

## 10. PDF SPECIFICATION (ReportLab, `pdf/report.py`)
- Page: **A4**, portrait, generous margins, built entirely **in memory** (`BytesIO`). Never write PDFs to disk.
- **Fonts:** the built-in Helvetica has no ₹ glyph. Bundle and register **Noto Sans** (Regular and Bold, SIL OFL) from `assets/fonts/` with `pdfmetrics.registerFont`. Test that "₹" renders.
- Content, following SRS 8.1/8.2: title **DAILY SALES REPORT**; `Date: DD-MM-YYYY` (the session's business date); **OPENING DETAILS** (Opening Cash, Opening Cash Paid *only if > 0 or provided*, Opening Balance); **DAILY SALES** (Sale, Total, GPay, Cash); **CLOSING DETAILS** (Closing Cash Paid *only if provided*, Closing Balance); footer "End of Report."
- Right-aligned amounts in Indian grouping (`₹1,00,000`). Hide optional rows when no payment occurred. No logos, no extra information.
- Response headers: `Content-Type: application/pdf`, `Content-Disposition: attachment; filename="daily-sales-DD-MM-YYYY.pdf"`.
- Unit test: generate the PDF from the fixture in 7.2 and assert it is non-empty and starts with `%PDF`; extract the text if a library is available and check the key figures.

---

## 11. SYSTEM WORKFLOWS (document diagrams in `docs/WORKFLOWS.md`)

### 11.1 Login
```text
Browser → POST /api/auth/login → Flask checks hash → sets signed cookie → 200
Browser → GET /api/day/current → resolves state → Dashboard renders
```

### 11.2 Add purchase
```text
Form valid → generate client_request_id → POST /api/purchases
Flask: session must be OPEN → load product → snapshot name/price → total = price × qty → insert
→ 201 {purchase}  → UI refetches /day/current → table and summary update → form resets
Network error → keep form → retry with the same client_request_id → no duplicate
```

### 11.3 End of day
```text
Submit Day → confirm modal → Continue → End-of-Day form
Inputs change → POST /day/reconcile-preview → server breakdown (read-only display)
Generate Bill → POST /day/submit
   Flask: validate → compute → build PDF in memory → atomic OPEN→SUBMITTED → return PDF
   (PDF error ⇒ session stays OPEN, user retries)
Report page: show PDF → user clicks Download PDF → file saved on device
   → POST /day/complete → transaction: delete purchases + session, set last_completed_date
   → Dashboard shows empty "ALREADY_COMPLETED" state for today
Browser closed before download/complete → next login shows REPORT_PENDING → GET /day/report.pdf → download → complete
```

### 11.4 New day
```text
GET /day/current:
  session SUBMITTED                → REPORT_PENDING
  session OPEN, date < today       → UNFINISHED_PREVIOUS_DAY (warning, Add Purchase disabled, must Submit Day)
  session OPEN, date == today      → OPEN
  no session, completed today      → ALREADY_COMPLETED
  no session otherwise             → create today's session → OPEN
```

---

## 12. USER WORKFLOW (turn into a beginner-friendly `docs/USER_GUIDE.md` with short numbered steps and no technical terms)

**One-time setup (done by the owner/developer)**
1. Deploy the app. 2. Run the create-user command to set the username and password. 3. Log in and add every product with its price under **Manage Products**. 4. Record one test purchase and delete it to check everything works.

**Every day (shop assistant)**
1. Open the website on a phone or computer and log in. 2. Check the date at the top. 3. When a customer buys something, tap **Add Purchase**. 4. Choose the product. 5. Set the quantity. 6. Tap **Cash** or **GPay**. 7. Tap **Add**. It is saved immediately. 8. Repeat through the day. The website can be closed and reopened at any time, and nothing is lost. 9. If a purchase was entered wrongly, tap **Delete** next to it and confirm.

**End of day**
1. Tap **Submit Day**, read the warning, tap **Continue**. 2. Enter **Opening Cash** (cash already in the shop in the morning). 3. If cash was given to the owner in the morning, tick the box and enter the amount. 4. Check the automatic Sale, GPay, Cash and Total. 5. If cash was given to the owner in the evening, tick the box and enter the amount. 6. Check the **Closing Balance** (cash left in the shop). 7. Tap **Generate Bill**. 8. Tap **Download PDF** (and **Print** if needed). **Keep this PDF: it is the only permanent record.** 9. The app is now ready for tomorrow.

**Next morning**
- If yesterday was submitted: a fresh empty day starts.
- If yesterday was **not** submitted: a warning appears. Tap **Submit Day**, finish yesterday's report, then start today's sales.

**If something goes wrong:** "Could not save" means check the internet and tap the button again; "Session expired" means log in again; if the first page load is slow, wait about a minute (the free server is waking up).

---

## 13. SECURITY AND RELIABILITY CHECKLIST
- Password hashing via Werkzeug; no plaintext secrets in Git; `SECRET_KEY` and `MONGODB_URI` come from environment variables only.
- HTTPS only in production (Render provides it); secure, HttpOnly, SameSite session cookie.
- `Flask-Limiter` on `/auth/login` (e.g. 10 attempts/minute per IP) with the generic message "Incorrect username or password."
- Server-side validation of **every** input; the server recomputes all totals and never trusts the browser.
- Atomic state transitions and unique indexes prevent duplicate submissions and duplicate purchases.
- Cleanup runs **only** after the PDF was generated and the user's download succeeded, and only in a transaction.
- Security headers (`X-Content-Type-Options`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`) and no stack traces in responses.
- **Recovery for unfinished days:** every purchase is written to Atlas at once. Atlas M0 has no automated backups, so provide `backend/scripts/backup.md` explaining a manual `mongodump` of the `purchases` and `daily_sessions` collections, and note that upgrading to a paid tier enables backups.

---

## 14. TESTING AND ACCEPTANCE

**Automated (pytest + mongomock):** money parsing and rounding; every formula, including the 7.2 fixture and the four optional-payment combinations (none, opening only, closing only, both); validation failures (negative, paid > available); duplicate product names (case-insensitive); purchase snapshot survives product deletion; idempotent purchase creation; double-submit gives `409`; locked-day writes give `409`; the state machine for all branches in 7.3, including date rollover and `UNFINISHED_PREVIOUS_DAY`; cleanup leaves only `app_state`; the PDF starts with `%PDF`.

**Manual / browser (phone width 375 px and desktop):** log in, wrong password, log out; add and delete products with confirmation; add 5+ purchases mixing Cash/GPay; reload (data persists); delete a purchase and check totals; full end-of-day flow and the PDF contents (including ₹ symbol and A4 size); close the browser before download and confirm recovery via `REPORT_PENDING`; simulate offline while adding a purchase and confirm no duplicates on retry; simulate a next-day rollover (temporarily override the "today" function in tests or dev) to see the unfinished-day warning.

**Acceptance:** every one of the 25 business rules in SRS section 16 passes. The six pages exist and nothing beyond them. No browser storage is used for business data.

---

## 15. BUILD PHASES (verify before moving on)
1. **Scaffold:** repo, folder layout, `.gitignore`, env examples, Flask app factory, health route, Vite + React + Tailwind, Vite proxy, README skeleton.
2. **Database layer:** Atlas connection, `ensure_indexes()`, collections from section 6, `create-user` CLI.
3. **Auth:** login/logout/me, session cookie config, rate limit, Login page, protected routes, 401 handling.
4. **Products:** API + Manage Products page + delete confirmation.
5. **Money + calculations + day state machine:** services with unit tests first.
6. **Purchases:** API, Add Purchase page, Dashboard (summary, table, banners).
7. **End-of-day:** preview endpoint, confirmation modal, three-section form, validation.
8. **PDF + submit + complete:** ReportLab report, font bundling, submit/report/complete endpoints, Report page, cleanup.
9. **Polish and a11y pass:** large targets, toasts, loading/cold-start states, mobile layout, error wording.
10. **Deployment config:** `render.yaml`, rewrite rules, production env docs, GitHub push, deploy, smoke test on the live URLs.
11. **Documentation:** write all files in section 16 from the code as built.

## 16. DOCUMENTATION DELIVERABLES (create in `docs/` and keep accurate to the final code)
- `STACK.md`: the stack table from section 4, the versions actually used, why each was chosen, and the free-tier limits.
- `INTEGRATION.md`: how each piece connects (React ↔ Vite proxy ↔ Flask ↔ pymongo ↔ Atlas; ReportLab inside Flask; Render rewrites; Git → Render auto-deploy), env var reference, and a troubleshooting table (CORS/cookie problems, Atlas IP allow-list, cold start, missing ₹ glyph).
- `WORKFLOWS.md`: the system workflows from section 11 with sequence diagrams (Mermaid or ASCII) and the state machine.
- `USER_GUIDE.md`: the user workflow from section 12 for the shop assistant, in simple language.
- `API.md`: every endpoint with request/response examples and error codes.
- `DEPLOYMENT.md`: step-by-step Atlas, Render and GitHub setup, plus the backup note.
- `DECISIONS.md`: every assumption or deviation.
- `README.md`: overview, quick start, and links to the docs above.

## 17. Assumptions to record in `DECISIONS.md` unless the owner says otherwise
- Quantity is a whole number (1–9999).
- In `UNFINISHED_PREVIOUS_DAY`, adding purchases is disabled, but deleting that day's purchases and submitting are allowed.
- The business date uses `Asia/Kolkata`, and the day rolls over at midnight in that timezone.
- After "Download PDF", cleanup runs automatically. Print alone does not trigger cleanup.
- After a day is completed, a new session cannot be started on the same calendar day (`ALREADY_COMPLETED`), because the SRS forbids a second submission.
- "Total" in the report follows the SRS formula (`opening_balance + sale`), which includes GPay sales. "Cash" is the physical cash figure.

## 18. Definition of done
The app runs locally and on Render, all automated tests pass, the manual checklist in section 14 is complete, all documents in section 16 exist and match the code, and the produced PDF for the 7.2 fixture shows Opening Balance ₹4,000, Sale ₹8,000, Total ₹12,000, GPay ₹3,000, Cash ₹9,000 and Closing Balance ₹7,000 on a single A4 page.
# Daily Sales Manager

A simple, cloud-hosted, single-user web application for a shop assistant to record daily customer purchases (**Cash** or **GPay**), auto-calculate daily sales and cash balances, and finish the day by generating a printable **A4 PDF Daily Sales Report**.

## Features (MVP)

- Single-user login with hashed credentials, rate-limited login endpoint, and `HttpOnly` session cookies
- Product catalogue management (`Add`, `List`, `Delete` with confirmation modal; purchase snapshots preserved)
- Fast purchase entry with product search, quantity stepper (`1–9999`), distinct Cash/GPay buttons, live calculation, and idempotent network-retry protection (`client_request_id`)
- Automatic daily session management (`Asia/Kolkata`), `UNFINISHED_PREVIOUS_DAY` protection, `REPORT_PENDING` recovery, and `ALREADY_COMPLETED` locking
- End-of-day cash reconciliation with optional start-of-day and end-of-day owner payouts
- In-memory ReportLab A4 PDF generation with bundled **Noto Sans** (`₹` glyph support) and automatic transactional database cleanup after PDF download

## Repository Structure

```text
daily-sales-manager/
├─ README.md
├─ render.yaml
├─ .gitignore
├─ docs/
│  ├─ STACK.md
│  ├─ INTEGRATION.md
│  ├─ WORKFLOWS.md
│  ├─ USER_GUIDE.md
│  ├─ API.md
│  ├─ DEPLOYMENT.md
│  └─ DECISIONS.md
├─ backend/
│  ├─ wsgi.py
│  ├─ requirements.txt
│  ├─ pytest.ini
│  ├─ .env.example
│  ├─ scripts/backup.md
│  ├─ app/
│  │  ├─ __init__.py  config.py  db.py  auth.py  errors.py  extensions.py
│  │  ├─ routes/    health.py  auth.py  products.py  purchases.py  day.py
│  │  ├─ services/  money.py  calculations.py  day_state.py  cleanup.py
│  │  ├─ pdf/       report.py
│  │  └─ assets/fonts/  NotoSans-Regular.ttf  NotoSans-Bold.ttf
│  └─ tests/
└─ frontend/
   ├─ index.html  vite.config.js  package.json  .env.example
   └─ src/
      ├─ main.jsx  App.jsx  index.css
      ├─ api/client.js
      ├─ utils/money.js
      ├─ hooks/
      ├─ components/
      └─ pages/
```

## Quick Start (Local Development)

### 1. Backend (Flask API)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # Fill MONGODB_URI, MONGODB_DB=dsm_dev, and a strong SECRET_KEY
flask --app wsgi create-user
flask --app wsgi run --port 5000
```

### 2. Frontend (React + Vite)

In a second terminal:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev             # Proxies /api -> http://localhost:5000
```

Open `http://localhost:5173`.

## Running Tests & Production Build

```bash
# Backend unit & integration tests (uses mongomock)
cd backend
.\.venv\Scripts\pytest.exe -v

# Frontend production bundle
cd frontend
npm run build
```

## Documentation

- [Technology Stack & Versions](docs/STACK.md)
- [System Integration & Troubleshooting](docs/INTEGRATION.md)
- [System Workflows & State Machine](docs/WORKFLOWS.md)
- [Shop Assistant User Guide](docs/USER_GUIDE.md)
- [REST API Reference](docs/API.md)
- [Deployment Guide (Atlas + GitHub + Render)](docs/DEPLOYMENT.md)
- [Architectural Decisions](docs/DECISIONS.md)
- [Manual Database Backup Guide](backend/scripts/backup.md)

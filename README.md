# Daily Sales Manager

A simple, cloud-hosted, single-user web application for recording daily shop purchases (Cash / GPay), auto-calculating sales and cash balances, and generating printable A4 PDF daily sales reports.

## Project Structure

- `backend/` — Python Flask REST API, MongoDB (PyMongo), ReportLab PDF generation
- `frontend/` — React + Vite + Tailwind CSS UI
- `docs/` — Architecture, API, workflows, deployment, and user documentation

## Quick Start (Local Development)

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # set MONGODB_URI and SECRET_KEY
flask --app wsgi create-user
flask --app wsgi run --port 5000
```

### Frontend
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

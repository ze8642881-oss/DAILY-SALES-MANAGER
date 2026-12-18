# REST API Reference

Base path: `/api`

## Conventions

- **Content type:** JSON (`application/json`) for all request and response bodies, except PDF endpoints which return `application/pdf`.
- **CSRF / Mutation rule:** Every `POST` and `DELETE` request under `/api/*` must include `Content-Type: application/json` (otherwise `400 INVALID_CONTENT_TYPE`).
- **Authentication:** Every endpoint except `GET /api/health` and `POST /api/auth/login` requires an active `HttpOnly`, `SameSite=Lax` session cookie (`401 UNAUTHORIZED` if missing or expired).
- **Money representation:** Server responses return money as integer **paise** (`₹50.25` → `5025`). Inputs accept rupee strings or numbers with up to 2 decimal places (`"50.25"`).
- **Error format:**
  ```json
  {
    "error": {
      "code": "PRICE_INVALID",
      "message": "Please enter a price greater than zero."
    }
  }
  ```

---

## Health

### `GET /api/health`
Health check (no auth, no DB write).

- **Response `200`:**
  ```json
  { "status": "ok" }
  ```

---

## Authentication

### `POST /api/auth/login`
Authenticate the single shop assistant user and set the permanent session cookie (30 days). Rate-limited to **10 requests per minute** per IP.

- **Request:**
  ```json
  { "username": "shopkeeper", "password": "your-password" }
  ```
- **Response `200`:**
  ```json
  { "username": "shopkeeper" }
  ```
- **Errors:**
  - `401 INVALID_CREDENTIALS`: `"Incorrect username or password."`
  - `429 TOO_MANY_ATTEMPTS`: `"Incorrect username or password."`

### `POST /api/auth/logout`
Clear the session cookie (`@login_required`).

- **Request:** `{}`
- **Response `200`:** `{ "ok": true }`

### `GET /api/auth/me`
Return the signed-in username (`@login_required`).

- **Response `200`:** `{ "username": "shopkeeper" }`

---

## Products

### `GET /api/products`
List all products sorted case-insensitively by name (`@login_required`).

- **Response `200`:**
  ```json
  {
    "products": [
      {
        "id": "675a1234abcd5678ef901234",
        "name": "Milk 500ml",
        "price_paise": 3000,
        "created_at": "2026-12-03T06:00:00+00:00"
      }
    ]
  }
  ```

### `POST /api/products`
Create a product (`@login_required`).

- **Request:**
  ```json
  { "name": "Tea Powder", "price": "120.50" }
  ```
- **Response `201`:**
  ```json
  {
    "product": {
      "id": "675a1234abcd5678ef901235",
      "name": "Tea Powder",
      "price_paise": 12050,
      "created_at": "2026-12-03T06:05:00+00:00"
    }
  }
  ```
- **Errors:**
  - `400 PRODUCT_NAME_REQUIRED`, `400 PRODUCT_NAME_TOO_LONG`, `400 PRICE_INVALID`
  - `409 PRODUCT_DUPLICATE`: `"A product with this name already exists."`

### `DELETE /api/products/<product_id>`
Delete a product from the catalogue without modifying existing purchase snapshots (`@login_required`).

- **Request:** `{}`
- **Response `200`:** `{ "ok": true }`
- **Errors:** `404 PRODUCT_NOT_FOUND`

---

## Daily Session & Purchases

### `GET /api/day/current`
Resolve the active day state (`OPEN`, `UNFINISHED_PREVIOUS_DAY`, `REPORT_PENDING`, or `ALREADY_COMPLETED`), creating today's `OPEN` session atomically if eligible (`@login_required`).

- **Response `200`:**
  ```json
  {
    "state": "OPEN",
    "today": "2026-12-03",
    "business_date": "2026-12-03",
    "summary": {
      "total": 800000,
      "cash": 500000,
      "gpay": 300000,
      "count": 2
    },
    "purchases": [
      {
        "id": "675a...",
        "session_id": "675a...",
        "client_request_id": "550e8400-e29b-41d4-a716-446655440000",
        "product_id": "675a...",
        "product_name_snapshot": "Item Cash",
        "unit_price_snapshot_paise": 100000,
        "quantity": 5,
        "payment_method": "CASH",
        "total_paise": 500000,
        "created_at": "2026-12-03T08:15:00+00:00"
      }
    ],
    "session": {
      "id": "675a...",
      "business_date": "2026-12-03",
      "status": "OPEN",
      "opening_cash_paise": null,
      "opening_cash_paid_paise": null,
      "closing_cash_paid_paise": null,
      "totals": null,
      "submitted_at": null,
      "created_at": "2026-12-03T04:00:00+00:00"
    }
  }
  ```

### `POST /api/purchases`
Record a purchase using server-retrieved product price and server-computed total (`@login_required`). Repeated `client_request_id` within the same session returns `200` with the existing purchase without creating a duplicate.

- **Request:**
  ```json
  {
    "product_id": "675a1234abcd5678ef901234",
    "quantity": 3,
    "payment_method": "CASH",
    "client_request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
  ```
- **Response `201` (or `200` on idempotent retry):** `{ "purchase": { ... } }`
- **Errors:**
  - `400 CLIENT_REQUEST_ID_REQUIRED`, `400 CLIENT_REQUEST_ID_INVALID`, `400 PRODUCT_REQUIRED`, `400 QUANTITY_INVALID`, `400 PAYMENT_METHOD_INVALID`
  - `404 PRODUCT_NOT_FOUND`
  - `409 UNFINISHED_PREVIOUS_DAY` (when previous day is still `OPEN`)
  - `409 DAY_LOCKED` (when `REPORT_PENDING` or `ALREADY_COMPLETED`)

### `DELETE /api/purchases/<purchase_id>`
Delete a purchase from the active `OPEN` session (allowed in `OPEN` and `UNFINISHED_PREVIOUS_DAY`, `@login_required`).

- **Request:** `{}`
- **Response `200`:** `{ "ok": true }`
- **Errors:** `404 PURCHASE_NOT_FOUND`, `409 DAY_LOCKED`

---

## End-of-Day Reconciliation, PDF & Cleanup

### `POST /api/day/reconcile-preview`
Validate inputs and compute the end-of-day breakdown without writing to MongoDB (`@login_required`).

- **Request:**
  ```json
  {
    "opening_cash": "5000",
    "opening_cash_paid": "1000",
    "closing_cash_paid": "2000"
  }
  ```
  (`opening_cash_paid` and `closing_cash_paid` are optional / `null`.)
- **Response `200`:**
  ```json
  {
    "business_date": "2026-12-03",
    "opening_cash_paise": 500000,
    "opening_cash_paid_paise": 100000,
    "closing_cash_paid_paise": 200000,
    "totals": {
      "sale": 800000,
      "gpay": 300000,
      "cash_sales": 500000,
      "opening_balance": 400000,
      "cash": 900000,
      "total": 1200000,
      "closing_balance": 700000
    }
  }
  ```
- **Errors:** `400 OPENING_CASH_REQUIRED`, `400 OPENING_CASH_INVALID`, `400 OPENING_PAID_INVALID`, `400 OPENING_PAID_EXCEEDS_CASH`, `400 CLOSING_PAID_INVALID`, `400 CLOSING_PAID_EXCEEDS_CASH`, `409 DAY_LOCKED`

### `POST /api/day/submit`
Validate inputs, generate the A4 PDF in memory, atomically transition `OPEN → SUBMITTED`, and return the PDF (`@login_required`). If PDF generation raises an error, the session remains `OPEN`.

- **Request:** Same body as `/api/day/reconcile-preview`.
- **Response `200`:** `Content-Type: application/pdf`, `Content-Disposition: attachment; filename="daily-sales-DD-MM-YYYY.pdf"`.
- **Errors:** Same `400` validation errors as `/reconcile-preview`, plus `409 ALREADY_SUBMITTED`.

### `GET /api/day/report.pdf`
Regenerate the A4 PDF from the stored `SUBMITTED` session (`@login_required`).

- **Response `200`:** `Content-Type: application/pdf`.
- **Errors:** `404 REPORT_NOT_AVAILABLE`

### `POST /api/day/complete`
Delete the `SUBMITTED` session and its purchases, and upsert `app_state.last_completed_date` inside a MongoDB transaction (`@login_required`).

- **Request:** `{}`
- **Response `200`:** `{ "ok": true }`
- **Errors:** `409 NO_SUBMITTED_DAY`

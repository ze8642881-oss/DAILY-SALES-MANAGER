# System Workflows & Day State Machine

This document captures the core runtime workflows and the daily session state machine implemented in **Daily Sales Manager**.

## 1. Login Workflow

```mermaid
sequenceDiagram
    participant B as Browser
    participant API as Flask API
    participant DB as MongoDB Atlas

    B->>API: POST /api/auth/login {username, password}
    API->>DB: find_one users {username}
    API->>API: check_password_hash() (rate-limited 10/min)
    alt Invalid credentials
        API-->>B: 401 INVALID_CREDENTIALS
    else Valid credentials
        API-->>B: 200 {username} + HttpOnly SameSite=Lax cookie
        B->>API: GET /api/day/current
        API->>DB: Resolve session & purchases
        API-->>B: 200 {state, business_date, summary, purchases}
    end
```

## 2. Add Purchase Workflow (Idempotent)

```mermaid
sequenceDiagram
    participant B as Browser
    participant API as Flask API
    participant DB as MongoDB Atlas

    Note over B: Form valid -> generate client_request_id (UUID)
    B->>API: POST /api/purchases {product_id, quantity, payment_method, client_request_id}
    API->>API: require_open_session_for_add()
    API->>DB: Check existing (session_id, client_request_id)
    alt Already exists (network retry)
        API-->>B: 200 {purchase} (no duplicate)
    else New request
        API->>DB: Load product, snapshot name & unit_price_paise
        API->>API: total_paise = unit_price_paise * quantity
        API->>DB: insert_one purchases
        API-->>B: 201 {purchase}
    end
    B->>API: GET /api/day/current
    API-->>B: Updated summary cards & purchase list
```

If the network drops during `POST /api/purchases`, the form stays filled and keeps the same `client_request_id` so tapping **Add** again never creates a duplicate record.

## 3. End-of-Day Submission, PDF & Cleanup Workflow

```mermaid
sequenceDiagram
    participant B as Browser
    participant API as Flask API
    participant PDF as ReportLab (BytesIO)
    participant DB as MongoDB Atlas

    B->>B: Submit Day -> SRS 7.1 ConfirmModal -> Continue
    B->>API: POST /api/day/reconcile-preview (on input change)
    API-->>B: 200 server-computed breakdown (no DB writes)

    B->>API: POST /api/day/submit {opening_cash, opening_cash_paid?, closing_cash_paid?}
    API->>API: Validate & compute reconciliation
    API->>PDF: build_daily_report_pdf() in memory
    alt PDF generation fails
        PDF-->>API: Exception
        API-->>B: 500 (session stays OPEN for retry)
    else PDF bytes ready
        API->>DB: Atomic update {_id, status:"OPEN"} -> status:"SUBMITTED" + totals
        API-->>B: 200 application/pdf
    end

    B->>B: Render PDF in iframe (/report)
    B->>B: User taps Download PDF -> save file to device
    B->>API: POST /api/day/complete
    API->>DB: Transaction: delete purchases + delete session + upsert app_state.last_completed_date
    API-->>B: 200 {ok: true}
```

If the browser closes after `POST /api/day/submit` but before `Download PDF`, the next login sees `state = "REPORT_PENDING"` and lets the user open `/report` to re-download via `GET /api/day/report.pdf` and finish cleanup.

## 4. Day State Machine (`resolve_day_state`)

All dates use `SHOP_TIMEZONE` (`Asia/Kolkata`) via `zoneinfo.ZoneInfo`.

```mermaid
flowchart TD
    Start["GET /api/day/current (today = YYYY-MM-DD in Asia/Kolkata)"] --> HasSession{"daily_sessions doc exists?"}
    HasSession -- Yes --> IsSubmitted{"status == SUBMITTED?"}
    IsSubmitted -- Yes --> ReportPending["REPORT_PENDING<br/>(Add/Delete/Submit locked; Download Report enabled)"]
    IsSubmitted -- No (OPEN) --> DateCheck{"business_date < today?"}
    DateCheck -- Yes --> Unfinished["UNFINISHED_PREVIOUS_DAY<br/>(Warning banner; Add blocked; Delete & Submit allowed)"]
    DateCheck -- No --> Open["OPEN<br/>(Add, Delete, and Submit allowed)"]

    HasSession -- No --> CompletedToday{"app_state.last_completed_date == today?"}
    CompletedToday -- Yes --> AlreadyDone["ALREADY_COMPLETED<br/>(Read-only empty dashboard)"]
    CompletedToday -- No --> CreateSession["Atomic upsert OPEN session for today"] --> Open
```

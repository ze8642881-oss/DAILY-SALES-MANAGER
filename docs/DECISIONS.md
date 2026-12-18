# Architectural & Implementation Decisions

This document records assumptions and implementation decisions made in accordance with `SRS.md` and `PROMPT.md`.

## 1. Quantity Granularity
- **Decision:** Purchase quantity is validated as a whole number (`1–9999`) via `parse_quantity()` and `QuantityStepper`. Fractional quantities are rejected.

## 2. Unfinished Previous Day Behaviour
- **Decision:** In the `UNFINISHED_PREVIOUS_DAY` state, adding new purchases (`POST /api/purchases`) is blocked with `409 UNFINISHED_PREVIOUS_DAY` so days never mix, while deleting that previous day's purchases (`DELETE /api/purchases/<id>`) and submitting (`POST /api/day/submit`) remain allowed so the assistant can finish and generate the previous day's bill.

## 3. Business Date & Timezone (`Asia/Kolkata` + `tzdata`)
- **Decision:** `business_date` (`YYYY-MM-DD`) and midnight rollover are computed in `SHOP_TIMEZONE` (`Asia/Kolkata`) using `zoneinfo.ZoneInfo`, never server-local time.
- **Decision:** `tzdata` is pinned in `backend/requirements.txt` so `ZoneInfo("Asia/Kolkata")` works identically on Windows development machines and Linux production containers.

## 4. Cleanup Trigger After PDF Generation
- **Decision:** On `/report`, clicking **Download PDF** downloads the generated A4 PDF and automatically calls `POST /api/day/complete` to clear temporary session and purchase records. Clicking **Print** alone does not trigger cleanup.

## 5. One Completed Session per Calendar Day
- **Decision:** After a day is completed (`app_state.last_completed_date == today`), a second session cannot be started on the same calendar day (`ALREADY_COMPLETED`), enforcing the SRS rule against duplicate daily submissions.

## 6. Report "Total" vs "Cash" Semantics
- **Decision:** Following the SRS 7.2 formulas, **Total** in the end-of-day form and PDF equals `opening_balance + sale` (which includes both Cash and GPay sales), while **Cash** represents physical cash (`opening_balance + cash_sales`).

## 7. Optional Cash Paid Rows in PDF Report
- **Decision:** `Opening Cash Paid` and `Closing Cash Paid` rows are omitted from the generated PDF whenever the stored value is `None` or `0`, matching SRS 8.3 ("Hide optional payment rows when no payment occurred").

## 8. Database Driver, Transactions, and `mongomock` Testing
- **Decision:** `create_app({"TESTING": True, "DB": ...})` accepts an injected database instance (such as `mongomock`) so all 53 automated tests run without requiring a live MongoDB Atlas cluster.
- **Decision:** In `backend/app/services/cleanup.py`, when a real PyMongo `MongoClient` is present (Atlas M0 replica set), cleanup runs inside `client.start_session()` + `start_transaction()`. When `client` is `None` (in `mongomock` tests), the same three write operations execute sequentially.

## 9. Confirmation Persistence Across Tab Reload on `/submit`
- **Decision:** Navigating from Dashboard **Submit Day → Continue** passes `location.state.confirmedSubmit = true`, which persists in browser history on reload of `/submit`, while navigating directly to `/submit` in a new tab always prompts the SRS 7.1 confirmation modal first.

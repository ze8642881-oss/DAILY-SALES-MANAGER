# Architectural & Implementation Decisions

This document records ambiguities resolved during implementation in accordance with `SRS.md` and `PROMPT.md`.

## 1. Timezone Support (`tzdata`)
- **Decision:** Include `tzdata` in `backend/requirements.txt` so Python's `zoneinfo.ZoneInfo("Asia/Kolkata")` works consistently on Windows development machines as well as Linux production containers.

## 2. Database Driver & Testing (`pymongo` + `mongomock`)
- **Decision:** Support passing a pre-configured PyMongo database instance (e.g., from `mongomock.MongoClient`) into `create_app({"TESTING": True, "DB": ...})` so automated tests run fast and deterministically without requiring a live MongoDB Atlas connection.
- **Decision:** In `cleanup.py`, when a real PyMongo `MongoClient` is active (such as MongoDB Atlas M0), cleanup (`delete_many` purchases, `delete_one` session, upsert `app_state`) runs inside `client.start_session()` + `start_transaction()`. When `client` is `None` (in `mongomock` tests), those same operations execute sequentially without `start_session()`.

## 3. Optional Cash Paid Rows in PDF Report
- **Decision:** `Opening Cash Paid` and `Closing Cash Paid` rows are omitted from the generated PDF whenever the stored value is `None` or `0`, matching SRS 8.3 ("Hide optional payment rows when no payment occurred").


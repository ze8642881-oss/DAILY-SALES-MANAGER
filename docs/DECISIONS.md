# Architectural & Implementation Decisions

This document records ambiguities resolved during implementation in accordance with `SRS.md` and `PROMPT.md`.

## 1. Timezone Support (`tzdata`)
- **Decision:** Include `tzdata` in `backend/requirements.txt` so Python's `zoneinfo.ZoneInfo("Asia/Kolkata")` works consistently on Windows development machines as well as Linux production containers.

## 2. Database Driver & Testing (`pymongo` + `mongomock`)
- **Decision:** Support passing a pre-configured PyMongo database instance (e.g., from `mongomock.MongoClient`) into `create_app({"TESTING": True, "DB": ...})` so automated tests run fast and deterministically without requiring a live MongoDB Atlas connection.

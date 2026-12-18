import re

from app.pdf.report import build_daily_report_pdf
from app.routes import day as day_routes
from app.services import day_state
from app.services.cleanup import complete_submitted_day


def test_build_daily_report_pdf_a4_and_single_page():
    pdf_bytes = build_daily_report_pdf(
        business_date="2026-12-03",
        opening_cash_paise=500000,
        opening_cash_paid_paise=100000,
        closing_cash_paid_paise=200000,
        totals={
            "opening_balance": 400000,
            "sale": 800000,
            "cash_sales": 500000,
            "gpay": 300000,
            "cash": 900000,
            "total": 1200000,
            "closing_balance": 700000,
        },
    )

    assert len(pdf_bytes) > 1000
    assert pdf_bytes.startswith(b"%PDF")
    assert b"%%EOF" in pdf_bytes
    assert b"NotoSans" in pdf_bytes
    # A4 portrait dimensions in points (~595 x 842)
    assert b"595.27" in pdf_bytes and b"841.88" in pdf_bytes
    # Single page (/Type /Page excluding /Type /Pages)
    page_objs = re.findall(rb"/Type\s*/Page(?!s)\b", pdf_bytes)
    assert len(page_objs) == 1

    # Without optional payments produces a smaller PDF cleanly
    pdf_no_opt = build_daily_report_pdf(
        business_date="2026-12-03",
        opening_cash_paise=500000,
        opening_cash_paid_paise=None,
        closing_cash_paid_paise=None,
        totals={
            "opening_balance": 500000,
            "sale": 800000,
            "cash_sales": 500000,
            "gpay": 300000,
            "cash": 1000000,
            "total": 1300000,
            "closing_balance": 1000000,
        },
    )
    assert pdf_no_opt.startswith(b"%PDF")
    assert len(pdf_no_opt) < len(pdf_bytes)


def test_submit_report_and_complete_lifecycle(auth_client, mock_db, monkeypatch):
    monkeypatch.setattr(day_state, "get_shop_today", lambda _tz="Asia/Kolkata": "2026-12-03")

    # Cannot download report or complete while still OPEN
    auth_client.get("/api/day/current")
    assert auth_client.get("/api/day/report.pdf").status_code == 404
    assert auth_client.post("/api/day/complete", json={}).status_code == 409

    # Seed SRS 7.2 fixture
    p1 = auth_client.post("/api/products", json={"name": "Cash Item", "price": "1000"}).get_json()["product"]["id"]
    p2 = auth_client.post("/api/products", json={"name": "GPay Item", "price": "1500"}).get_json()["product"]["id"]
    auth_client.post(
        "/api/purchases",
        json={"product_id": p1, "quantity": 5, "payment_method": "CASH", "client_request_id": "sub-1"},
    )
    auth_client.post(
        "/api/purchases",
        json={"product_id": p2, "quantity": 2, "payment_method": "GPAY", "client_request_id": "sub-2"},
    )

    submit_payload = {
        "opening_cash": "5000",
        "opening_cash_paid": "1000",
        "closing_cash_paid": "2000",
    }
    res = auth_client.post("/api/day/submit", json=submit_payload)
    assert res.status_code == 200
    assert res.mimetype == "application/pdf"
    assert 'filename="daily-sales-03-12-2026.pdf"' in res.headers.get("Content-Disposition", "")
    assert res.data.startswith(b"%PDF")

    # Session is now SUBMITTED (REPORT_PENDING)
    day_pending = auth_client.get("/api/day/current").get_json()
    assert day_pending["state"] == "REPORT_PENDING"
    assert day_pending["session"]["totals"]["closing_balance"] == 700000

    # Double submit is rejected with 409 ALREADY_SUBMITTED
    res_dup = auth_client.post("/api/day/submit", json=submit_payload)
    assert res_dup.status_code == 409
    assert res_dup.get_json()["error"]["code"] == "ALREADY_SUBMITTED"

    # Re-download report.pdf works while REPORT_PENDING
    redownload = auth_client.get("/api/day/report.pdf")
    assert redownload.status_code == 200
    assert redownload.mimetype == "application/pdf"
    assert redownload.data.startswith(b"%PDF")

    # Complete cleans up purchases + session and sets app_state.last_completed_date
    comp = auth_client.post("/api/day/complete", json={})
    assert comp.status_code == 200
    assert comp.get_json() == {"ok": True}

    assert mock_db["purchases"].count_documents({}) == 0
    assert mock_db["daily_sessions"].count_documents({}) == 0
    state_doc = mock_db["app_state"].find_one({"_id": "state"})
    assert state_doc["last_completed_date"] == "2026-12-03"

    # Day is now ALREADY_COMPLETED and product catalog remains intact
    day_done = auth_client.get("/api/day/current").get_json()
    assert day_done["state"] == "ALREADY_COMPLETED"
    assert day_done["purchases"] == []
    assert len(auth_client.get("/api/products").get_json()["products"]) == 2
    assert auth_client.post("/api/day/submit", json=submit_payload).status_code == 409
    assert auth_client.get("/api/day/report.pdf").status_code == 404


def test_pdf_failure_leaves_session_open_for_retry(auth_client, mock_db, monkeypatch):
    monkeypatch.setattr(day_state, "get_shop_today", lambda _tz="Asia/Kolkata": "2026-12-03")
    auth_client.get("/api/day/current")

    def boom(**_kwargs):
        raise RuntimeError("Simulated PDF failure")

    monkeypatch.setattr(day_routes, "build_daily_report_pdf", boom)

    res = auth_client.post("/api/day/submit", json={"opening_cash": "500"})
    assert res.status_code == 500
    session_doc = mock_db["daily_sessions"].find_one({})
    assert session_doc["status"] == "OPEN"
    assert session_doc["totals"] is None


def test_unfinished_previous_day_submit_uses_previous_date(auth_client, monkeypatch):
    monkeypatch.setattr(day_state, "get_shop_today", lambda _tz="Asia/Kolkata": "2026-12-02")
    auth_client.get("/api/day/current")

    monkeypatch.setattr(day_state, "get_shop_today", lambda _tz="Asia/Kolkata": "2026-12-03")
    res = auth_client.post("/api/day/submit", json={"opening_cash": "100"})
    assert res.status_code == 200
    assert 'filename="daily-sales-02-12-2026.pdf"' in res.headers.get("Content-Disposition", "")

    assert auth_client.post("/api/day/complete", json={}).status_code == 200
    # Now 2026-12-03 opens fresh automatically since 2026-12-02 was completed
    fresh = auth_client.get("/api/day/current").get_json()
    assert fresh["state"] == "OPEN"
    assert fresh["business_date"] == "2026-12-03"


def test_cleanup_uses_transaction_when_client_present(mock_db):
    res = mock_db["daily_sessions"].insert_one(
        {"business_date": "2026-12-03", "status": "SUBMITTED"}
    )
    session_id = res.inserted_id
    mock_db["purchases"].insert_one({"session_id": session_id, "client_request_id": "t1"})

    events = []

    class FakeTxn:
        def __enter__(self):
            events.append("txn_enter")
            return self

        def __exit__(self, exc_type, exc, tb):
            events.append("txn_exit")

    class FakeSession:
        def __enter__(self):
            events.append("session_enter")
            return self

        def __exit__(self, exc_type, exc, tb):
            events.append("session_exit")

        def start_transaction(self):
            return FakeTxn()

    class FakeClient:
        def start_session(self):
            return FakeSession()

    # mongomock rejects session=... kwarg, so wrap collection methods briefly or verify start_session called
    class SessionIgnoringCollection:
        def __init__(self, col):
            self._col = col

        def delete_many(self, filt, **_kw):
            return self._col.delete_many(filt)

        def delete_one(self, filt, **_kw):
            return self._col.delete_one(filt)

        def update_one(self, filt, upd, upsert=False, **_kw):
            return self._col.update_one(filt, upd, upsert=upsert)

        def find_one(self, filt):
            return self._col.find_one(filt)

    wrapped_db = {
        "purchases": SessionIgnoringCollection(mock_db["purchases"]),
        "daily_sessions": SessionIgnoringCollection(mock_db["daily_sessions"]),
        "app_state": SessionIgnoringCollection(mock_db["app_state"]),
    }

    completed_date = complete_submitted_day(wrapped_db, client=FakeClient())
    assert completed_date == "2026-12-03"
    assert events == ["session_enter", "txn_enter", "txn_exit", "session_exit"]
    assert mock_db["purchases"].count_documents({}) == 0
    assert mock_db["daily_sessions"].count_documents({}) == 0
    assert mock_db["app_state"].find_one({"_id": "state"})["last_completed_date"] == "2026-12-03"

from datetime import datetime, timezone

from app.services import day_state


def test_reconcile_preview_requires_auth(client):
    res = client.post("/api/day/reconcile-preview", json={"opening_cash": "100"})
    assert res.status_code == 401


def test_reconcile_preview_srs_fixture_writes_nothing(auth_client, mock_db, monkeypatch):
    monkeypatch.setattr(day_state, "get_shop_today", lambda _tz="Asia/Kolkata": "2026-12-03")

    p1 = auth_client.post("/api/products", json={"name": "Item A", "price": "1000"}).get_json()["product"]["id"]
    p2 = auth_client.post("/api/products", json={"name": "Item B", "price": "1500"}).get_json()["product"]["id"]

    auth_client.post(
        "/api/purchases",
        json={"product_id": p1, "quantity": 5, "payment_method": "CASH", "client_request_id": "rec-1"},
    )
    auth_client.post(
        "/api/purchases",
        json={"product_id": p2, "quantity": 2, "payment_method": "GPAY", "client_request_id": "rec-2"},
    )

    session_before = mock_db["daily_sessions"].find_one({})

    res = auth_client.post(
        "/api/day/reconcile-preview",
        json={
            "opening_cash": "5000",
            "opening_cash_paid": "1000",
            "closing_cash_paid": "2000",
        },
    )
    assert res.status_code == 200
    body = res.get_json()
    assert body["business_date"] == "2026-12-03"
    assert body["opening_cash_paise"] == 500000
    assert body["opening_cash_paid_paise"] == 100000
    assert body["closing_cash_paid_paise"] == 200000
    assert body["totals"] == {
        "opening_balance": 400000,
        "sale": 800000,
        "cash_sales": 500000,
        "gpay": 300000,
        "cash": 900000,
        "total": 1200000,
        "closing_balance": 700000,
    }

    # Verify nothing was written to daily_sessions
    session_after = mock_db["daily_sessions"].find_one({})
    assert session_after == session_before
    assert session_after["status"] == "OPEN"
    assert session_after["totals"] is None


def test_reconcile_preview_optional_payments_and_validation(auth_client, monkeypatch):
    monkeypatch.setattr(day_state, "get_shop_today", lambda _tz="Asia/Kolkata": "2026-12-03")
    p1 = auth_client.post("/api/products", json={"name": "Tea", "price": "50"}).get_json()["product"]["id"]
    auth_client.post(
        "/api/purchases",
        json={"product_id": p1, "quantity": 4, "payment_method": "CASH", "client_request_id": "opt-1"},
    )

    # Opening cash 0, no optional payments
    res0 = auth_client.post("/api/day/reconcile-preview", json={"opening_cash": "0"})
    assert res0.status_code == 200
    assert res0.get_json()["totals"]["cash"] == 20000
    assert res0.get_json()["totals"]["closing_balance"] == 20000
    assert res0.get_json()["opening_cash_paid_paise"] is None
    assert res0.get_json()["closing_cash_paid_paise"] is None

    # Opening paid > opening cash
    bad1 = auth_client.post(
        "/api/day/reconcile-preview",
        json={"opening_cash": "100", "opening_cash_paid": "150"},
    )
    assert bad1.status_code == 400
    assert bad1.get_json()["error"]["code"] == "OPENING_PAID_EXCEEDS_CASH"

    # Closing paid > cash (opening 100 + cash sales 200 = 300; try 301)
    bad2 = auth_client.post(
        "/api/day/reconcile-preview",
        json={"opening_cash": "100", "closing_cash_paid": "301"},
    )
    assert bad2.status_code == 400
    assert bad2.get_json()["error"]["code"] == "CLOSING_PAID_EXCEEDS_CASH"

    # Missing opening cash
    bad3 = auth_client.post("/api/day/reconcile-preview", json={})
    assert bad3.status_code == 400
    assert bad3.get_json()["error"]["code"] == "OPENING_CASH_REQUIRED"


def test_reconcile_preview_allowed_on_unfinished_previous_day_and_blocked_when_locked(
    auth_client, mock_db, monkeypatch
):
    monkeypatch.setattr(day_state, "get_shop_today", lambda _tz="Asia/Kolkata": "2026-12-02")
    auth_client.get("/api/day/current")

    monkeypatch.setattr(day_state, "get_shop_today", lambda _tz="Asia/Kolkata": "2026-12-03")
    prev_res = auth_client.post("/api/day/reconcile-preview", json={"opening_cash": "500"})
    assert prev_res.status_code == 200
    assert prev_res.get_json()["business_date"] == "2026-12-02"

    # Locked when SUBMITTED
    mock_db["daily_sessions"].update_one({}, {"$set": {"status": "SUBMITTED"}})
    locked1 = auth_client.post("/api/day/reconcile-preview", json={"opening_cash": "500"})
    assert locked1.status_code == 409
    assert locked1.get_json()["error"]["code"] == "DAY_LOCKED"

    # Locked when ALREADY_COMPLETED
    mock_db["daily_sessions"].delete_many({})
    mock_db["app_state"].update_one(
        {"_id": "state"},
        {"$set": {"last_completed_date": "2026-12-03", "completed_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    locked2 = auth_client.post("/api/day/reconcile-preview", json={"opening_cash": "500"})
    assert locked2.status_code == 409
    assert locked2.get_json()["error"]["code"] == "DAY_LOCKED"

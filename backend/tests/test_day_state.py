from datetime import datetime, timezone

import pytest

from app.errors import ApiError
from app.services.day_state import (
    STATE_ALREADY_COMPLETED,
    STATE_OPEN,
    STATE_REPORT_PENDING,
    STATE_UNFINISHED_PREVIOUS_DAY,
    get_shop_today,
    require_open_session_for_add,
    require_open_session_for_modify_or_submit,
    resolve_day_state,
)


def test_get_shop_today_uses_asia_kolkata_timezone():
    # 2026-12-02 18:45 UTC == 2026-12-03 00:15 IST
    utc_dt = datetime(2026, 12, 2, 18, 45, tzinfo=timezone.utc)
    assert get_shop_today("Asia/Kolkata", now=utc_dt) == "2026-12-03"


def test_state_machine_creates_open_session_and_is_idempotent(mock_db):
    ctx1 = resolve_day_state(mock_db, today="2026-12-03")
    assert ctx1["state"] == STATE_OPEN
    assert ctx1["business_date"] == "2026-12-03"
    assert ctx1["purchases"] == []
    assert ctx1["summary"] == {"total": 0, "cash": 0, "gpay": 0, "count": 0}
    assert mock_db["daily_sessions"].count_documents({}) == 1

    ctx2 = resolve_day_state(mock_db, today="2026-12-03")
    assert ctx2["state"] == STATE_OPEN
    assert ctx2["session"]["id"] == ctx1["session"]["id"]
    assert mock_db["daily_sessions"].count_documents({}) == 1


def test_state_machine_unfinished_previous_day_preserves_data(mock_db):
    ctx = resolve_day_state(mock_db, today="2026-12-02")
    session_id = ctx["_session_doc"]["_id"]
    mock_db["purchases"].insert_one(
        {
            "session_id": session_id,
            "client_request_id": "req-prev-1",
            "product_id": None,
            "product_name_snapshot": "Tea",
            "unit_price_snapshot_paise": 2000,
            "quantity": 2,
            "payment_method": "CASH",
            "total_paise": 4000,
            "created_at": datetime.now(timezone.utc),
        }
    )

    # Next calendar day begins without submitting 2026-12-02
    rolled = resolve_day_state(mock_db, today="2026-12-03")
    assert rolled["state"] == STATE_UNFINISHED_PREVIOUS_DAY
    assert rolled["today"] == "2026-12-03"
    assert rolled["business_date"] == "2026-12-02"
    assert len(rolled["purchases"]) == 1
    assert rolled["summary"] == {"total": 4000, "cash": 4000, "gpay": 0, "count": 1}
    assert mock_db["daily_sessions"].count_documents({}) == 1

    # Add is blocked, modify/submit is allowed
    with pytest.raises(ApiError) as exc_add:
        require_open_session_for_add(mock_db, today="2026-12-03")
    assert exc_add.value.status_code == 409
    assert exc_add.value.code == "UNFINISHED_PREVIOUS_DAY"

    allowed = require_open_session_for_modify_or_submit(mock_db, today="2026-12-03")
    assert allowed["business_date"] == "2026-12-02"


def test_state_machine_report_pending_locks_writes(mock_db):
    ctx = resolve_day_state(mock_db, today="2026-12-03")
    mock_db["daily_sessions"].update_one(
        {"_id": ctx["_session_doc"]["_id"]},
        {"$set": {"status": "SUBMITTED"}},
    )

    pending = resolve_day_state(mock_db, today="2026-12-03")
    assert pending["state"] == STATE_REPORT_PENDING

    with pytest.raises(ApiError) as exc_add:
        require_open_session_for_add(mock_db, today="2026-12-03")
    assert exc_add.value.status_code == 409
    assert exc_add.value.code == "DAY_LOCKED"

    with pytest.raises(ApiError) as exc_mod:
        require_open_session_for_modify_or_submit(mock_db, today="2026-12-03")
    assert exc_mod.value.status_code == 409
    assert exc_mod.value.code == "DAY_LOCKED"


def test_state_machine_already_completed_and_next_day_rollover(mock_db):
    mock_db["app_state"].update_one(
        {"_id": "state"},
        {"$set": {"last_completed_date": "2026-12-03", "completed_at": datetime.now(timezone.utc)}},
        upsert=True,
    )

    same_day = resolve_day_state(mock_db, today="2026-12-03")
    assert same_day["state"] == STATE_ALREADY_COMPLETED
    assert same_day["session"] is None
    assert same_day["purchases"] == []
    assert mock_db["daily_sessions"].count_documents({}) == 0

    with pytest.raises(ApiError) as exc_add:
        require_open_session_for_add(mock_db, today="2026-12-03")
    assert exc_add.value.status_code == 409
    assert exc_add.value.code == "DAY_LOCKED"

    with pytest.raises(ApiError) as exc_mod:
        require_open_session_for_modify_or_submit(mock_db, today="2026-12-03")
    assert exc_mod.value.status_code == 409
    assert exc_mod.value.code == "DAY_LOCKED"

    # Next calendar day starts fresh OPEN session automatically
    next_day = resolve_day_state(mock_db, today="2026-12-04")
    assert next_day["state"] == STATE_OPEN
    assert next_day["business_date"] == "2026-12-04"
    assert mock_db["daily_sessions"].count_documents({}) == 1

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from pymongo import ASCENDING
from pymongo.errors import DuplicateKeyError

from app.errors import ApiError
from app.services.calculations import compute_daily_summary

STATE_OPEN = "OPEN"
STATE_UNFINISHED_PREVIOUS_DAY = "UNFINISHED_PREVIOUS_DAY"
STATE_REPORT_PENDING = "REPORT_PENDING"
STATE_ALREADY_COMPLETED = "ALREADY_COMPLETED"


def get_shop_today(tz_name: str = "Asia/Kolkata", now: datetime | None = None) -> str:
    """Return today's YYYY-MM-DD date string in the configured shop timezone."""
    tz = ZoneInfo(tz_name)
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return current.astimezone(tz).strftime("%Y-%m-%d")


def _serialize_session(session: dict | None) -> dict | None:
    if session is None:
        return None
    submitted_at = session.get("submitted_at")
    created_at = session.get("created_at")
    return {
        "id": str(session["_id"]),
        "business_date": session["business_date"],
        "status": session["status"],
        "opening_cash_paise": session.get("opening_cash_paise"),
        "opening_cash_paid_paise": session.get("opening_cash_paid_paise"),
        "closing_cash_paid_paise": session.get("closing_cash_paid_paise"),
        "totals": session.get("totals"),
        "submitted_at": submitted_at.isoformat() if hasattr(submitted_at, "isoformat") else submitted_at,
        "created_at": created_at.isoformat() if hasattr(created_at, "isoformat") else created_at,
    }


def _serialize_purchase(doc: dict) -> dict:
    created_at = doc.get("created_at")
    return {
        "id": str(doc["_id"]),
        "session_id": str(doc["session_id"]),
        "client_request_id": doc["client_request_id"],
        "product_id": str(doc["product_id"]) if doc.get("product_id") else None,
        "product_name_snapshot": doc["product_name_snapshot"],
        "unit_price_snapshot_paise": doc["unit_price_snapshot_paise"],
        "quantity": doc["quantity"],
        "payment_method": doc["payment_method"],
        "total_paise": doc["total_paise"],
        "created_at": created_at.isoformat() if hasattr(created_at, "isoformat") else created_at,
    }


def resolve_day_state(
    db,
    *,
    today: str | None = None,
    tz_name: str = "Asia/Kolkata",
) -> dict:
    """Resolve the daily session state machine and return current day context.

    Resolution order:
    1. Existing daily_sessions document:
       - status == SUBMITTED -> REPORT_PENDING
       - status == OPEN and business_date < today -> UNFINISHED_PREVIOUS_DAY
       - status == OPEN and business_date >= today -> OPEN
    2. No daily_sessions document:
       - app_state.last_completed_date == today -> ALREADY_COMPLETED
       - otherwise -> atomically create today's session -> OPEN
    """
    resolved_today = today or get_shop_today(tz_name)
    session = db["daily_sessions"].find_one({})

    if session is not None:
        if session["status"] == "SUBMITTED":
            state = STATE_REPORT_PENDING
        elif session["business_date"] < resolved_today:
            state = STATE_UNFINISHED_PREVIOUS_DAY
        else:
            state = STATE_OPEN

        purchases = list(
            db["purchases"]
            .find({"session_id": session["_id"]})
            .sort("created_at", ASCENDING)
        )
        summary = compute_daily_summary(purchases)
        return {
            "state": state,
            "today": resolved_today,
            "business_date": session["business_date"],
            "summary": summary,
            "purchases": [_serialize_purchase(p) for p in purchases],
            "session": _serialize_session(session),
            "_session_doc": session,
        }

    app_state = db["app_state"].find_one({"_id": "state"})
    if app_state is not None and app_state.get("last_completed_date") == resolved_today:
        return {
            "state": STATE_ALREADY_COMPLETED,
            "today": resolved_today,
            "business_date": resolved_today,
            "summary": compute_daily_summary([]),
            "purchases": [],
            "session": None,
            "_session_doc": None,
        }

    now = datetime.now(timezone.utc)
    try:
        db["daily_sessions"].update_one(
            {"business_date": resolved_today},
            {
                "$setOnInsert": {
                    "business_date": resolved_today,
                    "status": "OPEN",
                    "opening_cash_paise": None,
                    "opening_cash_paid_paise": None,
                    "closing_cash_paid_paise": None,
                    "totals": None,
                    "submitted_at": None,
                    "created_at": now,
                }
            },
            upsert=True,
        )
    except DuplicateKeyError:
        pass

    session = db["daily_sessions"].find_one({"business_date": resolved_today})
    purchases = list(
        db["purchases"]
        .find({"session_id": session["_id"]})
        .sort("created_at", ASCENDING)
    )
    summary = compute_daily_summary(purchases)
    return {
        "state": STATE_OPEN,
        "today": resolved_today,
        "business_date": session["business_date"],
        "summary": summary,
        "purchases": [_serialize_purchase(p) for p in purchases],
        "session": _serialize_session(session),
        "_session_doc": session,
    }


def require_open_session_for_add(
    db,
    *,
    today: str | None = None,
    tz_name: str = "Asia/Kolkata",
) -> dict:
    """Return the active session if adding purchases is allowed, else raise 409."""
    ctx = resolve_day_state(db, today=today, tz_name=tz_name)
    state = ctx["state"]
    if state == STATE_UNFINISHED_PREVIOUS_DAY:
        raise ApiError(
            "UNFINISHED_PREVIOUS_DAY",
            "Please complete the previous day's sales and generate its bill before starting today's records.",
            409,
        )
    if state in (STATE_REPORT_PENDING, STATE_ALREADY_COMPLETED):
        raise ApiError(
            "DAY_LOCKED",
            "Sales for this day have already been submitted and locked.",
            409,
        )
    return ctx["_session_doc"]


def require_open_session_for_modify_or_submit(
    db,
    *,
    today: str | None = None,
    tz_name: str = "Asia/Kolkata",
) -> dict:
    """Return the active OPEN session (including UNFINISHED_PREVIOUS_DAY), else raise 409."""
    ctx = resolve_day_state(db, today=today, tz_name=tz_name)
    if ctx["state"] in (STATE_REPORT_PENDING, STATE_ALREADY_COMPLETED):
        raise ApiError(
            "DAY_LOCKED",
            "Sales for this day have already been submitted and locked.",
            409,
        )
    return ctx["_session_doc"]

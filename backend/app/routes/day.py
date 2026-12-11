from flask import Blueprint, current_app, jsonify, request

from app.auth import login_required
from app.db import get_db
from app.services.calculations import (
    compute_reconciliation,
    parse_reconciliation_inputs,
)
from app.services.day_state import (
    require_open_session_for_modify_or_submit,
    resolve_day_state,
)

day_bp = Blueprint("day", __name__, url_prefix="/day")


@day_bp.get("/current")
@login_required
def get_current_day():
    db = get_db()
    tz_name = current_app.config.get("SHOP_TIMEZONE", "Asia/Kolkata")
    ctx = resolve_day_state(db, tz_name=tz_name)
    return jsonify(
        {
            "state": ctx["state"],
            "today": ctx["today"],
            "business_date": ctx["business_date"],
            "summary": ctx["summary"],
            "purchases": ctx["purchases"],
            "session": ctx["session"],
        }
    ), 200


@day_bp.post("/reconcile-preview")
@login_required
def reconcile_preview():
    db = get_db()
    tz_name = current_app.config.get("SHOP_TIMEZONE", "Asia/Kolkata")
    session = require_open_session_for_modify_or_submit(db, tz_name=tz_name)

    opening_cash_paise, opening_paid_paise, closing_paid_paise = parse_reconciliation_inputs(
        request.get_json(silent=True)
    )

    purchases = list(db["purchases"].find({"session_id": session["_id"]}))
    result = compute_reconciliation(
        purchases,
        opening_cash_paise=opening_cash_paise,
        opening_cash_paid_paise=opening_paid_paise,
        closing_cash_paid_paise=closing_paid_paise,
    )

    return jsonify(
        {
            "business_date": session["business_date"],
            **result,
        }
    ), 200

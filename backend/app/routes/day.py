from flask import Blueprint, current_app, jsonify

from app.auth import login_required
from app.db import get_db
from app.services.day_state import resolve_day_state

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

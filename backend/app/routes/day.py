from datetime import datetime, timezone

from flask import Blueprint, Response, current_app, jsonify, request

from app.auth import login_required
from app.db import get_db
from app.errors import ApiError
from app.pdf.report import build_daily_report_pdf, format_date_ddmmyyyy
from app.services.calculations import (
    compute_reconciliation,
    parse_reconciliation_inputs,
)
from app.services.cleanup import complete_submitted_day
from app.services.day_state import (
    STATE_ALREADY_COMPLETED,
    STATE_REPORT_PENDING,
    require_open_session_for_modify_or_submit,
    resolve_day_state,
)

day_bp = Blueprint("day", __name__, url_prefix="/day")


def _pdf_response(pdf_bytes: bytes, business_date: str) -> Response:
    filename = f"daily-sales-{format_date_ddmmyyyy(business_date)}.pdf"
    return Response(
        pdf_bytes,
        status=200,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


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


@day_bp.post("/submit")
@login_required
def submit_day():
    db = get_db()
    tz_name = current_app.config.get("SHOP_TIMEZONE", "Asia/Kolkata")
    ctx = resolve_day_state(db, tz_name=tz_name)
    if ctx["state"] in (STATE_REPORT_PENDING, STATE_ALREADY_COMPLETED):
        raise ApiError(
            "ALREADY_SUBMITTED",
            "Sales for this day have already been submitted.",
            409,
        )

    session = ctx["_session_doc"]
    opening_cash_paise, opening_paid_paise, closing_paid_paise = parse_reconciliation_inputs(
        request.get_json(silent=True)
    )

    purchases = list(db["purchases"].find({"session_id": session["_id"]}))
    recon = compute_reconciliation(
        purchases,
        opening_cash_paise=opening_cash_paise,
        opening_cash_paid_paise=opening_paid_paise,
        closing_cash_paid_paise=closing_paid_paise,
    )

    # Build PDF in memory BEFORE changing session status so a PDF failure leaves the session OPEN
    pdf_bytes = build_daily_report_pdf(
        business_date=session["business_date"],
        opening_cash_paise=recon["opening_cash_paise"],
        opening_cash_paid_paise=recon["opening_cash_paid_paise"],
        closing_cash_paid_paise=recon["closing_cash_paid_paise"],
        totals=recon["totals"],
    )

    now = datetime.now(timezone.utc)
    update_res = db["daily_sessions"].update_one(
        {"_id": session["_id"], "status": "OPEN"},
        {
            "$set": {
                "status": "SUBMITTED",
                "opening_cash_paise": recon["opening_cash_paise"],
                "opening_cash_paid_paise": recon["opening_cash_paid_paise"],
                "closing_cash_paid_paise": recon["closing_cash_paid_paise"],
                "totals": recon["totals"],
                "submitted_at": now,
            }
        },
    )
    if update_res.matched_count == 0:
        raise ApiError(
            "ALREADY_SUBMITTED",
            "Sales for this day have already been submitted.",
            409,
        )

    return _pdf_response(pdf_bytes, session["business_date"])


@day_bp.get("/report.pdf")
@login_required
def download_report_pdf():
    db = get_db()
    session = db["daily_sessions"].find_one({"status": "SUBMITTED"})
    if session is None or not session.get("totals"):
        raise ApiError(
            "REPORT_NOT_AVAILABLE",
            "No submitted daily report is available to download.",
            404,
        )

    pdf_bytes = build_daily_report_pdf(
        business_date=session["business_date"],
        opening_cash_paise=session["opening_cash_paise"],
        opening_cash_paid_paise=session.get("opening_cash_paid_paise"),
        closing_cash_paid_paise=session.get("closing_cash_paid_paise"),
        totals=session["totals"],
    )
    return _pdf_response(pdf_bytes, session["business_date"])


@day_bp.post("/complete")
@login_required
def complete_day():
    db = get_db()
    client = current_app.extensions.get("mongo_client")
    complete_submitted_day(db, client=client)
    return jsonify({"ok": True}), 200

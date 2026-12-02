from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, request
from pymongo.errors import DuplicateKeyError

from app.auth import login_required
from app.db import get_db, parse_object_id
from app.errors import ApiError
from app.services.calculations import compute_purchase_total
from app.services.day_state import (
    _serialize_purchase,
    require_open_session_for_add,
    require_open_session_for_modify_or_submit,
)
from app.services.money import parse_quantity

purchases_bp = Blueprint("purchases", __name__, url_prefix="/purchases")

VALID_PAYMENT_METHODS = {"CASH", "GPAY"}
MAX_CLIENT_REQUEST_ID_LEN = 128


@purchases_bp.post("")
@login_required
def create_purchase():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("INVALID_REQUEST", "Please enter valid purchase details.", 400)

    db = get_db()
    tz_name = current_app.config.get("SHOP_TIMEZONE", "Asia/Kolkata")
    session = require_open_session_for_add(db, tz_name=tz_name)

    raw_req_id = data.get("client_request_id")
    if not isinstance(raw_req_id, str) or not raw_req_id.strip():
        raise ApiError("CLIENT_REQUEST_ID_REQUIRED", "Invalid purchase request.", 400)
    client_request_id = raw_req_id.strip()
    if len(client_request_id) > MAX_CLIENT_REQUEST_ID_LEN:
        raise ApiError("CLIENT_REQUEST_ID_INVALID", "Invalid purchase request.", 400)

    # Idempotent retry check before validating mutable catalog
    existing = db["purchases"].find_one(
        {"session_id": session["_id"], "client_request_id": client_request_id}
    )
    if existing is not None:
        return jsonify({"purchase": _serialize_purchase(existing)}), 200

    raw_product_id = data.get("product_id")
    if not isinstance(raw_product_id, str) or not raw_product_id.strip():
        raise ApiError("PRODUCT_REQUIRED", "Please select a product.", 400)
    product_oid = parse_object_id(raw_product_id.strip())
    if product_oid is None:
        raise ApiError("PRODUCT_NOT_FOUND", "Selected product was not found.", 404)

    product = db["products"].find_one({"_id": product_oid})
    if product is None:
        raise ApiError("PRODUCT_NOT_FOUND", "Selected product was not found.", 404)

    quantity = parse_quantity(data.get("quantity"))

    raw_payment = data.get("payment_method")
    if not isinstance(raw_payment, str) or raw_payment.strip().upper() not in VALID_PAYMENT_METHODS:
        raise ApiError("PAYMENT_METHOD_INVALID", "Please choose Cash or GPay.", 400)
    payment_method = raw_payment.strip().upper()

    unit_price_paise = int(product["price_paise"])
    total_paise = compute_purchase_total(unit_price_paise, quantity)

    doc = {
        "session_id": session["_id"],
        "client_request_id": client_request_id,
        "product_id": product["_id"],
        "product_name_snapshot": product["name"],
        "unit_price_snapshot_paise": unit_price_paise,
        "quantity": quantity,
        "payment_method": payment_method,
        "total_paise": total_paise,
        "created_at": datetime.now(timezone.utc),
    }

    try:
        result = db["purchases"].insert_one(doc)
    except DuplicateKeyError:
        existing = db["purchases"].find_one(
            {"session_id": session["_id"], "client_request_id": client_request_id}
        )
        if existing is not None:
            return jsonify({"purchase": _serialize_purchase(existing)}), 200
        raise

    doc["_id"] = result.inserted_id
    return jsonify({"purchase": _serialize_purchase(doc)}), 201


@purchases_bp.delete("/<purchase_id>")
@login_required
def delete_purchase(purchase_id: str):
    db = get_db()
    tz_name = current_app.config.get("SHOP_TIMEZONE", "Asia/Kolkata")
    session = require_open_session_for_modify_or_submit(db, tz_name=tz_name)

    oid = parse_object_id(purchase_id)
    if oid is None:
        raise ApiError("PURCHASE_NOT_FOUND", "Purchase not found.", 404)

    result = db["purchases"].delete_one({"_id": oid, "session_id": session["_id"]})
    if result.deleted_count == 0:
        raise ApiError("PURCHASE_NOT_FOUND", "Purchase not found.", 404)

    return jsonify({"ok": True}), 200

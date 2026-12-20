from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from pymongo import ASCENDING
from pymongo.errors import DuplicateKeyError

from app.auth import login_required
from app.db import get_db, parse_object_id
from app.errors import ApiError
from app.services.money import MAX_PRICE_PAISE, parse_rupees_to_paise

products_bp = Blueprint("products", __name__, url_prefix="/products")

MAX_PRODUCT_NAME_LENGTH = 120


def _serialize_product(doc: dict) -> dict:
    created_at = doc.get("created_at")
    return {
        "id": str(doc["_id"]),
        "name": doc["name"],
        "price_paise": doc["price_paise"],
        "created_at": created_at.isoformat() if hasattr(created_at, "isoformat") else created_at,
    }


@products_bp.get("")
@login_required
def list_products():
    db = get_db()
    docs = list(
        db["products"]
        .find({})
        .sort([("name_lower", ASCENDING), ("price_paise", ASCENDING)])
    )
    return jsonify({"products": [_serialize_product(d) for d in docs]}), 200


@products_bp.post("")
@login_required
def create_product():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("INVALID_REQUEST", "Please enter valid product details.", 400)

    raw_name = data.get("name")
    if not isinstance(raw_name, str) or not raw_name.strip():
        raise ApiError("PRODUCT_NAME_REQUIRED", "Please enter a product name.", 400)

    name = raw_name.strip()
    if len(name) > MAX_PRODUCT_NAME_LENGTH:
        raise ApiError(
            "PRODUCT_NAME_TOO_LONG",
            f"Product name cannot be longer than {MAX_PRODUCT_NAME_LENGTH} characters.",
            400,
        )

    price_paise = parse_rupees_to_paise(
        data.get("price"),
        allow_zero=False,
        max_paise=MAX_PRICE_PAISE,
        field_label="price",
        invalid_code="PRICE_INVALID",
    )

    name_lower = name.lower()
    db = get_db()
    if (
        db["products"].find_one({"name_lower": name_lower, "price_paise": price_paise})
        is not None
    ):
        raise ApiError(
            "PRODUCT_DUPLICATE",
            "This product with the same price already exists.",
            409,
        )

    doc = {
        "name": name,
        "name_lower": name_lower,
        "price_paise": price_paise,
        "created_at": datetime.now(timezone.utc),
    }

    try:
        result = db["products"].insert_one(doc)
    except DuplicateKeyError:
        raise ApiError(
            "PRODUCT_DUPLICATE",
            "This product with the same price already exists.",
            409,
        )

    doc["_id"] = result.inserted_id
    return jsonify({"product": _serialize_product(doc)}), 201


@products_bp.delete("/<product_id>")
@login_required
def delete_product(product_id: str):
    oid = parse_object_id(product_id)
    if oid is None:
        raise ApiError("PRODUCT_NOT_FOUND", "Product not found.", 404)

    db = get_db()
    result = db["products"].delete_one({"_id": oid})
    if result.deleted_count == 0:
        raise ApiError("PRODUCT_NOT_FOUND", "Product not found.", 404)

    return jsonify({"ok": True}), 200

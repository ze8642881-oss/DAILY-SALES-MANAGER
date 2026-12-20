from bson import ObjectId
from bson.errors import InvalidId
from flask import current_app
from pymongo import ASCENDING, MongoClient
from pymongo.errors import OperationFailure

from app.errors import ApiError


def ensure_indexes(db) -> None:
    """Create all MongoDB indexes idempotently."""
    db["users"].create_index([("username", ASCENDING)], unique=True)

    # Migrate legacy single-field unique index on products.name_lower if present
    for idx_name, idx_info in list(db["products"].index_information().items()):
        if idx_info.get("key") == [("name_lower", 1)]:
            try:
                db["products"].drop_index(idx_name)
            except (OperationFailure, KeyError):
                pass

    db["products"].create_index(
        [("name_lower", ASCENDING), ("price_paise", ASCENDING)],
        unique=True,
    )
    db["daily_sessions"].create_index([("business_date", ASCENDING)], unique=True)
    db["purchases"].create_index([("session_id", ASCENDING), ("created_at", ASCENDING)])
    db["purchases"].create_index(
        [("session_id", ASCENDING), ("client_request_id", ASCENDING)],
        unique=True,
    )


def init_db(app) -> None:
    """Attach the MongoDB database handle to app.extensions and ensure indexes."""
    injected_db = app.config.get("DB")
    if injected_db is not None:
        app.extensions["mongo_client"] = None
        app.extensions["mongo_db"] = injected_db
        ensure_indexes(injected_db)
        return

    uri = app.config.get("MONGODB_URI", "").strip()
    if not uri:
        app.extensions["mongo_client"] = None
        app.extensions["mongo_db"] = None
        return

    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    db = client[app.config["MONGODB_DB"]]
    app.extensions["mongo_client"] = client
    app.extensions["mongo_db"] = db
    ensure_indexes(db)


def get_db():
    """Return the active MongoDB database handle."""
    db = current_app.extensions.get("mongo_db")
    if db is None:
        raise ApiError(
            "DB_NOT_CONFIGURED",
            "Database is not configured. Please check server settings.",
            500,
        )
    return db


def parse_object_id(value: str):
    """Parse a MongoDB ObjectId string or return None if invalid."""
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None

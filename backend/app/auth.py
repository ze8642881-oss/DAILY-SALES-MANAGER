from datetime import datetime, timezone
from functools import wraps

from flask import g, session
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import get_db, parse_object_id
from app.errors import ApiError


def login_required(fn):
    """Require an active authenticated user session."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id:
            raise ApiError(
                "UNAUTHORIZED",
                "Your session has expired. Please log in again.",
                401,
            )

        oid = parse_object_id(user_id)
        if oid is None:
            session.clear()
            raise ApiError(
                "UNAUTHORIZED",
                "Your session has expired. Please log in again.",
                401,
            )

        db = get_db()
        user = db["users"].find_one({"_id": oid})
        if user is None:
            session.clear()
            raise ApiError(
                "UNAUTHORIZED",
                "Your session has expired. Please log in again.",
                401,
            )

        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper


def authenticate_user(db, username: str, password: str):
    """Return user document if credentials are valid, else None."""
    if not isinstance(username, str) or not isinstance(password, str):
        return None
    clean_username = username.strip()
    if not clean_username or not password:
        return None
    user = db["users"].find_one({"username": clean_username})
    if not user or not check_password_hash(user["password_hash"], password):
        return None
    return user


def upsert_single_user(db, username: str, password: str) -> str:
    """Create the single shop assistant user or update its password.

    Refuses to create a second user if a different username already exists.
    """
    clean_username = (username or "").strip()
    if not clean_username:
        raise ValueError("Username cannot be empty.")
    if not password:
        raise ValueError("Password cannot be empty.")

    now = datetime.now(timezone.utc)
    password_hash = generate_password_hash(password)
    existing = db["users"].find_one({})

    if existing is None:
        db["users"].insert_one(
            {
                "username": clean_username,
                "password_hash": password_hash,
                "created_at": now,
            }
        )
        return "created"

    if existing["username"] != clean_username:
        raise ValueError(
            f"User '{existing['username']}' already exists. Only one user is allowed."
        )

    db["users"].update_one(
        {"_id": existing["_id"]},
        {"$set": {"password_hash": password_hash, "updated_at": now}},
    )
    return "updated"

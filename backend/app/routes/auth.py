from flask import Blueprint, g, jsonify, request, session

from app.auth import authenticate_user, login_required
from app.db import get_db
from app.errors import ApiError
from app.extensions import limiter

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.post("/login")
@limiter.limit("10 per minute")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("INVALID_CREDENTIALS", "Incorrect username or password.", 401)

    username = data.get("username")
    password = data.get("password")
    db = get_db()
    user = authenticate_user(db, username, password)
    if user is None:
        raise ApiError("INVALID_CREDENTIALS", "Incorrect username or password.", 401)

    session.clear()
    session.permanent = True
    session["user_id"] = str(user["_id"])
    session["username"] = user["username"]
    return jsonify({"username": user["username"]}), 200


@auth_bp.post("/logout")
@login_required
def logout():
    session.clear()
    return jsonify({"ok": True}), 200


@auth_bp.get("/me")
@login_required
def me():
    return jsonify({"username": g.current_user["username"]}), 200

from datetime import datetime, timezone

from app.errors import ApiError


def _run_cleanup_ops(db, session_doc: dict, mongo_session=None) -> str:
    kwargs = {"session": mongo_session} if mongo_session is not None else {}
    now = datetime.now(timezone.utc)

    db["purchases"].delete_many({"session_id": session_doc["_id"]}, **kwargs)
    deleted = db["daily_sessions"].delete_one(
        {"_id": session_doc["_id"], "status": "SUBMITTED"},
        **kwargs,
    )
    if deleted.deleted_count == 0:
        raise ApiError(
            "NO_SUBMITTED_DAY",
            "There is no submitted report waiting to be completed.",
            409,
        )

    db["app_state"].update_one(
        {"_id": "state"},
        {
            "$set": {
                "last_completed_date": session_doc["business_date"],
                "completed_at": now,
            }
        },
        upsert=True,
        **kwargs,
    )
    return session_doc["business_date"]


def complete_submitted_day(db, *, client=None) -> str:
    """Clean up a SUBMITTED day's temporary data and mark today completed.

    Runs inside a MongoDB transaction when a real MongoClient is available.
    """
    session_doc = db["daily_sessions"].find_one({"status": "SUBMITTED"})
    if session_doc is None:
        raise ApiError(
            "NO_SUBMITTED_DAY",
            "There is no submitted report waiting to be completed.",
            409,
        )

    if client is not None:
        with client.start_session() as mongo_session:
            with mongo_session.start_transaction():
                return _run_cleanup_ops(db, session_doc, mongo_session=mongo_session)

    return _run_cleanup_ops(db, session_doc, mongo_session=None)

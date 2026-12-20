from pymongo import ASCENDING

from app.db import ensure_indexes


def test_ensure_indexes_created_and_idempotent(mock_db):
    ensure_indexes(mock_db)
    ensure_indexes(mock_db)

    users_idx = mock_db["users"].index_information()
    assert any(
        idx.get("unique") and idx["key"] == [("username", 1)]
        for idx in users_idx.values()
    )

    products_idx = mock_db["products"].index_information()
    assert not any(
        idx["key"] == [("name_lower", 1)]
        for idx in products_idx.values()
    )
    assert any(
        idx.get("unique") and idx["key"] == [("name_lower", 1), ("price_paise", 1)]
        for idx in products_idx.values()
    )

    sessions_idx = mock_db["daily_sessions"].index_information()
    assert any(
        idx.get("unique") and idx["key"] == [("business_date", 1)]
        for idx in sessions_idx.values()
    )

    purchases_idx = mock_db["purchases"].index_information()
    assert any(
        idx["key"] == [("session_id", 1), ("created_at", 1)]
        for idx in purchases_idx.values()
    )
    assert any(
        idx.get("unique") and idx["key"] == [("session_id", 1), ("client_request_id", 1)]
        for idx in purchases_idx.values()
    )


def test_ensure_indexes_drops_legacy_name_lower_index(mock_db):
    mock_db["products"].create_index([("name_lower", ASCENDING)], unique=True)
    ensure_indexes(mock_db)
    ensure_indexes(mock_db)

    products_idx = mock_db["products"].index_information()
    assert not any(idx["key"] == [("name_lower", 1)] for idx in products_idx.values())
    assert any(
        idx.get("unique") and idx["key"] == [("name_lower", 1), ("price_paise", 1)]
        for idx in products_idx.values()
    )


def test_create_user_cli_creates_updates_and_refuses_second(app, mock_db):
    runner = app.test_cli_runner()

    res1 = runner.invoke(
        args=["create-user", "--username", "assistant", "--password", "pass123"]
    )
    assert res1.exit_code == 0
    assert "created successfully" in res1.output

    doc = mock_db["users"].find_one({"username": "assistant"})
    assert doc is not None
    assert doc["password_hash"] != "pass123"

    # Same username updates password
    res2 = runner.invoke(
        args=["create-user", "--username", "assistant", "--password", "newpass456"]
    )
    assert res2.exit_code == 0
    assert "updated successfully" in res2.output
    assert mock_db["users"].count_documents({}) == 1

    # Different username is refused
    res3 = runner.invoke(
        args=["create-user", "--username", "otheruser", "--password", "pass123"]
    )
    assert res3.exit_code != 0
    assert "Only one user is allowed" in res3.output
    assert mock_db["users"].count_documents({}) == 1

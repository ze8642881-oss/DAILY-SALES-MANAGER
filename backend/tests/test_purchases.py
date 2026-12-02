from datetime import datetime, timezone

from app.services import day_state


def test_day_and_purchase_routes_require_auth(client):
    assert client.get("/api/day/current").status_code == 401
    assert client.post("/api/purchases", json={}).status_code == 401
    assert client.delete("/api/purchases/123", json={}).status_code == 401


def test_create_purchase_snapshots_product_and_is_idempotent(auth_client, mock_db):
    p_res = auth_client.post("/api/products", json={"name": "Coffee", "price": "45.50"})
    assert p_res.status_code == 201
    product_id = p_res.get_json()["product"]["id"]

    # Server computes total and ignores any client-sent price/total
    res1 = auth_client.post(
        "/api/purchases",
        json={
            "product_id": product_id,
            "quantity": 3,
            "payment_method": "CASH",
            "client_request_id": "req-abc-1",
            "total_paise": 1,
        },
    )
    assert res1.status_code == 201
    purchase = res1.get_json()["purchase"]
    assert purchase["product_name_snapshot"] == "Coffee"
    assert purchase["unit_price_snapshot_paise"] == 4550
    assert purchase["quantity"] == 3
    assert purchase["payment_method"] == "CASH"
    assert purchase["total_paise"] == 13650

    # Repeated client_request_id returns existing purchase without duplicating
    res_retry = auth_client.post(
        "/api/purchases",
        json={
            "product_id": product_id,
            "quantity": 3,
            "payment_method": "CASH",
            "client_request_id": "req-abc-1",
        },
    )
    assert res_retry.status_code == 200
    assert res_retry.get_json()["purchase"]["id"] == purchase["id"]
    assert mock_db["purchases"].count_documents({}) == 1

    # Add a GPay purchase and then delete the product from catalogue
    res2 = auth_client.post(
        "/api/purchases",
        json={
            "product_id": product_id,
            "quantity": 2,
            "payment_method": "GPAY",
            "client_request_id": "req-abc-2",
        },
    )
    assert res2.status_code == 201

    assert auth_client.delete(f"/api/products/{product_id}", json={}).status_code == 200

    day_res = auth_client.get("/api/day/current")
    assert day_res.status_code == 200
    body = day_res.get_json()
    assert body["state"] == "OPEN"
    assert body["summary"] == {
        "total": 22750,
        "cash": 13650,
        "gpay": 9100,
        "count": 2,
    }
    assert len(body["purchases"]) == 2
    assert body["purchases"][0]["product_name_snapshot"] == "Coffee"


def test_purchase_validation_and_delete(auth_client):
    p_res = auth_client.post("/api/products", json={"name": "Sugar", "price": "50"})
    product_id = p_res.get_json()["product"]["id"]

    # Missing/invalid fields
    assert auth_client.post("/api/purchases", json={}).status_code == 400
    assert (
        auth_client.post(
            "/api/purchases",
            json={"product_id": "", "quantity": 1, "payment_method": "CASH", "client_request_id": "r1"},
        ).status_code
        == 400
    )
    assert (
        auth_client.post(
            "/api/purchases",
            json={"product_id": product_id, "quantity": 0, "payment_method": "CASH", "client_request_id": "r2"},
        ).status_code
        == 400
    )
    assert (
        auth_client.post(
            "/api/purchases",
            json={"product_id": product_id, "quantity": 1, "payment_method": "CARD", "client_request_id": "r3"},
        ).status_code
        == 400
    )
    assert (
        auth_client.post(
            "/api/purchases",
            json={"product_id": "nonexistent", "quantity": 1, "payment_method": "CASH", "client_request_id": "r4"},
        ).status_code
        == 404
    )

    # Create and delete
    created = auth_client.post(
        "/api/purchases",
        json={"product_id": product_id, "quantity": 2, "payment_method": "CASH", "client_request_id": "r5"},
    )
    assert created.status_code == 201
    purchase_id = created.get_json()["purchase"]["id"]

    del_res = auth_client.delete(f"/api/purchases/{purchase_id}", json={})
    assert del_res.status_code == 200
    assert del_res.get_json() == {"ok": True}

    assert auth_client.delete(f"/api/purchases/{purchase_id}", json={}).status_code == 404
    assert auth_client.delete("/api/purchases/bad-id", json={}).status_code == 404

    day_res = auth_client.get("/api/day/current").get_json()
    assert day_res["summary"] == {"total": 0, "cash": 0, "gpay": 0, "count": 0}
    assert day_res["purchases"] == []


def test_unfinished_previous_day_blocks_add_but_allows_delete(auth_client, monkeypatch):
    p_res = auth_client.post("/api/products", json={"name": "Bread", "price": "35"})
    product_id = p_res.get_json()["product"]["id"]

    monkeypatch.setattr(day_state, "get_shop_today", lambda _tz="Asia/Kolkata": "2026-12-02")
    created = auth_client.post(
        "/api/purchases",
        json={"product_id": product_id, "quantity": 1, "payment_method": "CASH", "client_request_id": "day1-r1"},
    )
    assert created.status_code == 201
    purchase_id = created.get_json()["purchase"]["id"]

    # Roll over to next day
    monkeypatch.setattr(day_state, "get_shop_today", lambda _tz="Asia/Kolkata": "2026-12-03")
    day_res = auth_client.get("/api/day/current").get_json()
    assert day_res["state"] == "UNFINISHED_PREVIOUS_DAY"
    assert day_res["business_date"] == "2026-12-02"
    assert day_res["today"] == "2026-12-03"

    # Adding new purchase is blocked with 409
    blocked = auth_client.post(
        "/api/purchases",
        json={"product_id": product_id, "quantity": 1, "payment_method": "CASH", "client_request_id": "day2-r1"},
    )
    assert blocked.status_code == 409
    assert blocked.get_json()["error"]["code"] == "UNFINISHED_PREVIOUS_DAY"

    # Deleting previous day's purchase is allowed
    del_res = auth_client.delete(f"/api/purchases/{purchase_id}", json={})
    assert del_res.status_code == 200


def test_locked_states_block_add_and_delete(auth_client, mock_db, monkeypatch):
    monkeypatch.setattr(day_state, "get_shop_today", lambda _tz="Asia/Kolkata": "2026-12-03")
    p_res = auth_client.post("/api/products", json={"name": "Oil", "price": "150"})
    product_id = p_res.get_json()["product"]["id"]

    created = auth_client.post(
        "/api/purchases",
        json={"product_id": product_id, "quantity": 1, "payment_method": "GPAY", "client_request_id": "lock-r1"},
    )
    purchase_id = created.get_json()["purchase"]["id"]

    # Lock via SUBMITTED -> REPORT_PENDING
    mock_db["daily_sessions"].update_one({}, {"$set": {"status": "SUBMITTED"}})

    add_locked = auth_client.post(
        "/api/purchases",
        json={"product_id": product_id, "quantity": 1, "payment_method": "CASH", "client_request_id": "lock-r2"},
    )
    assert add_locked.status_code == 409
    assert add_locked.get_json()["error"]["code"] == "DAY_LOCKED"

    del_locked = auth_client.delete(f"/api/purchases/{purchase_id}", json={})
    assert del_locked.status_code == 409
    assert del_locked.get_json()["error"]["code"] == "DAY_LOCKED"

    # Lock via ALREADY_COMPLETED
    mock_db["purchases"].delete_many({})
    mock_db["daily_sessions"].delete_many({})
    mock_db["app_state"].update_one(
        {"_id": "state"},
        {"$set": {"last_completed_date": "2026-12-03", "completed_at": datetime.now(timezone.utc)}},
        upsert=True,
    )

    assert auth_client.get("/api/day/current").get_json()["state"] == "ALREADY_COMPLETED"
    assert (
        auth_client.post(
            "/api/purchases",
            json={"product_id": product_id, "quantity": 1, "payment_method": "CASH", "client_request_id": "lock-r3"},
        ).status_code
        == 409
    )
    assert auth_client.delete(f"/api/purchases/{purchase_id}", json={}).status_code == 409

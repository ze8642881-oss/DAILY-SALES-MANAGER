from bson import ObjectId


def test_create_list_and_sort_products(auth_client):
    res_empty = auth_client.get("/api/products")
    assert res_empty.status_code == 200
    assert res_empty.get_json() == {"products": []}

    p1 = auth_client.post("/api/products", json={"name": "Tea Powder", "price": "120.50"})
    assert p1.status_code == 201
    assert p1.get_json()["product"]["price_paise"] == 12050

    p2 = auth_client.post("/api/products", json={"name": "biscuits", "price": 25})
    assert p2.status_code == 201
    assert p2.get_json()["product"]["price_paise"] == 2500

    p3 = auth_client.post("/api/products", json={"name": "Rice", "price": "60"})
    assert p3.status_code == 201

    p4 = auth_client.post("/api/products", json={"name": "Rice", "price": "50"})
    assert p4.status_code == 201

    res_list = auth_client.get("/api/products")
    assert res_list.status_code == 200
    items = [(p["name"], p["price_paise"]) for p in res_list.get_json()["products"]]
    assert items == [
        ("biscuits", 2500),
        ("Rice", 5000),
        ("Rice", 6000),
        ("Tea Powder", 12050),
    ]


def test_same_name_different_price_allowed_and_same_price_rejected(auth_client):
    res1 = auth_client.post("/api/products", json={"name": "Milk 500ml", "price": "30"})
    assert res1.status_code == 201

    # Same name (case-insensitive) with different price is allowed
    res2 = auth_client.post("/api/products", json={"name": "milk 500ml", "price": "32"})
    assert res2.status_code == 201

    # Same name (case-insensitive) AND same price returns 409
    res3 = auth_client.post("/api/products", json={"name": "milk 500ml", "price": "30.00"})
    assert res3.status_code == 409
    body = res3.get_json()
    assert body["error"]["code"] == "PRODUCT_DUPLICATE"
    assert body["error"]["message"] == "This product with the same price already exists."


def test_product_validation_errors(auth_client):
    bad_cases = [
        {"name": "   ", "price": "10"},
        {"name": "Rice", "price": "0"},
        {"name": "Rice", "price": "-5"},
        {"name": "Rice", "price": "10.123"},
        {"name": "Rice", "price": "abc"},
        {"name": "Rice", "price": "100001"},
    ]
    for payload in bad_cases:
        res = auth_client.post("/api/products", json=payload)
        assert res.status_code == 400
        assert "error" in res.get_json()


def test_delete_product_leaves_existing_purchases_untouched(auth_client, mock_db):
    created = auth_client.post("/api/products", json={"name": "Soap", "price": "40"})
    assert created.status_code == 201
    product_id = created.get_json()["product"]["id"]

    mock_db["purchases"].insert_one(
        {
            "session_id": ObjectId(),
            "client_request_id": "req-1",
            "product_id": ObjectId(product_id),
            "product_name_snapshot": "Soap",
            "unit_price_snapshot_paise": 4000,
            "quantity": 2,
            "payment_method": "CASH",
            "total_paise": 8000,
        }
    )

    deleted = auth_client.delete(f"/api/products/{product_id}", json={})
    assert deleted.status_code == 200
    assert deleted.get_json() == {"ok": True}

    assert auth_client.get("/api/products").get_json()["products"] == []
    purchase = mock_db["purchases"].find_one({"client_request_id": "req-1"})
    assert purchase is not None
    assert purchase["product_name_snapshot"] == "Soap"
    assert purchase["unit_price_snapshot_paise"] == 4000

    missing = auth_client.delete(f"/api/products/{product_id}", json={})
    assert missing.status_code == 404
    assert missing.get_json()["error"]["code"] == "PRODUCT_NOT_FOUND"

    invalid_id = auth_client.delete("/api/products/not-an-id", json={})
    assert invalid_id.status_code == 404


def test_purchases_store_snapshot_for_same_name_different_prices(auth_client):
    p50 = auth_client.post("/api/products", json={"name": "Rice", "price": "50"}).get_json()["product"]["id"]
    p60 = auth_client.post("/api/products", json={"name": "Rice", "price": "60"}).get_json()["product"]["id"]

    r1 = auth_client.post(
        "/api/purchases",
        json={"product_id": p50, "quantity": 2, "payment_method": "CASH", "client_request_id": "rice-1"},
    )
    r2 = auth_client.post(
        "/api/purchases",
        json={"product_id": p60, "quantity": 1, "payment_method": "GPAY", "client_request_id": "rice-2"},
    )
    assert r1.status_code == 201
    assert r2.status_code == 201

    # Delete the ₹50 variant and verify both purchase snapshots remain intact
    assert auth_client.delete(f"/api/products/{p50}", json={}).status_code == 200

    day_res = auth_client.get("/api/day/current").get_json()
    assert day_res["summary"] == {"total": 16000, "cash": 10000, "gpay": 6000, "count": 2}
    assert [(p["product_name_snapshot"], p["unit_price_snapshot_paise"]) for p in day_res["purchases"]] == [
        ("Rice", 5000),
        ("Rice", 6000),
    ]

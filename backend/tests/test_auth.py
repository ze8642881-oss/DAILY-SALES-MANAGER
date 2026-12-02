def test_protected_routes_require_login(client):
    for method, path in [
        ("GET", "/api/auth/me"),
        ("GET", "/api/products"),
        ("POST", "/api/auth/logout"),
    ]:
        res = client.open(
            path,
            method=method,
            headers={"Content-Type": "application/json"} if method == "POST" else {},
            json={} if method == "POST" else None,
        )
        assert res.status_code == 401
        assert res.get_json() == {
            "error": {
                "code": "UNAUTHORIZED",
                "message": "Your session has expired. Please log in again.",
            }
        }


def test_login_invalid_credentials(client, seeded_user):
    res = client.post(
        "/api/auth/login",
        json={"username": seeded_user["username"], "password": "wrong"},
    )
    assert res.status_code == 401
    assert res.get_json()["error"]["message"] == "Incorrect username or password."

    res2 = client.post(
        "/api/auth/login",
        json={"username": "nobody", "password": "wrong"},
    )
    assert res2.status_code == 401
    assert res2.get_json()["error"]["message"] == "Incorrect username or password."


def test_login_me_and_logout_flow(client, seeded_user):
    login_res = client.post(
        "/api/auth/login",
        json={"username": seeded_user["username"], "password": seeded_user["password"]},
    )
    assert login_res.status_code == 200
    assert login_res.get_json() == {"username": "shopkeeper"}

    set_cookie = login_res.headers.get("Set-Cookie", "")
    assert "HttpOnly" in set_cookie
    assert "SameSite=Lax" in set_cookie

    me_res = client.get("/api/auth/me")
    assert me_res.status_code == 200
    assert me_res.get_json() == {"username": "shopkeeper"}

    logout_res = client.post("/api/auth/logout", json={})
    assert logout_res.status_code == 200
    assert logout_res.get_json() == {"ok": True}

    me_after = client.get("/api/auth/me")
    assert me_after.status_code == 401


def test_mutation_requires_json_content_type(client, seeded_user):
    res = client.post("/api/auth/login", data="username=a&password=b")
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "INVALID_CONTENT_TYPE"


def test_login_rate_limit(client, seeded_user):
    for _ in range(10):
        res = client.post(
            "/api/auth/login",
            json={"username": "shopkeeper", "password": "wrong"},
        )
        assert res.status_code == 401

    limited = client.post(
        "/api/auth/login",
        json={"username": "shopkeeper", "password": "wrong"},
    )
    assert limited.status_code == 429
    assert limited.get_json()["error"]["message"] == "Incorrect username or password."

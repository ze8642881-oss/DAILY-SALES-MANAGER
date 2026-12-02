import mongomock
import pytest

from app import create_app
from app.auth import upsert_single_user
from app.extensions import limiter


@pytest.fixture
def mock_db():
    client = mongomock.MongoClient()
    return client["dsm_test"]


@pytest.fixture
def app(mock_db):
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key-for-pytest",
            "DB": mock_db,
            "RATELIMIT_STORAGE_URI": "memory://",
            "SESSION_COOKIE_SECURE": False,
        }
    )
    limiter.reset()
    return application


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def seeded_user(mock_db):
    upsert_single_user(mock_db, "shopkeeper", "secret123")
    return {"username": "shopkeeper", "password": "secret123"}


@pytest.fixture
def auth_client(client, seeded_user):
    res = client.post(
        "/api/auth/login",
        json={"username": seeded_user["username"], "password": seeded_user["password"]},
    )
    assert res.status_code == 200
    return client

import os
from datetime import timedelta


class Config:
    MONGODB_URI = os.environ.get("MONGODB_URI", "")
    MONGODB_DB = os.environ.get("MONGODB_DB", "dsm_dev")
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-insecure-change-me")
    APP_ENV = os.environ.get("APP_ENV", "development")
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(days=30)
    SHOP_TIMEZONE = os.environ.get("SHOP_TIMEZONE", "Asia/Kolkata")
    FRONTEND_ORIGIN = os.environ.get("FRONTEND_ORIGIN", "")
    RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")
    TESTING = False
    DB = None

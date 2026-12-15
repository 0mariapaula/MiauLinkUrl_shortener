import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOCAL_DATA_DIR = PROJECT_ROOT / ".data"
DEFAULT_DATABASE_URL = f"sqlite:///{(LOCAL_DATA_DIR / 'miaulink.sqlite3').as_posix()}"


class Config:
    URLS_FILE = str(PROJECT_ROOT / "urls.json")
    STATIC_FOLDER = PROJECT_ROOT / "static"
    PUBLIC_FOLDER = PROJECT_ROOT / "public"
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.getenv("SECRET_KEY")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "0") == "1"
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600
    BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:5000").rstrip("/")
    MAX_URL_LENGTH = 2048
    LINKS_PER_PAGE = 10
    RATELIMIT_DEFAULT = ["100 per hour"]
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_HEADERS_ENABLED = True
    TESTING = False
    TRUSTED_HOSTS = ["127.0.0.1", "localhost"]

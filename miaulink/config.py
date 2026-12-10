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
    RATELIMIT_DEFAULT = ["100 per hour"]
    RATELIMIT_STORAGE_URI = "memory://"
    TESTING = False

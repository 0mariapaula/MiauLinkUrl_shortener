from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Config:
    URLS_FILE = str(PROJECT_ROOT / "urls.json")
    STATIC_FOLDER = PROJECT_ROOT / "static"
    PUBLIC_FOLDER = PROJECT_ROOT / "public"
    RATELIMIT_DEFAULT = ["100 per hour"]
    RATELIMIT_STORAGE_URI = "memory://"
    TESTING = False

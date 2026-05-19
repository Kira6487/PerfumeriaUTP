import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "perfumeriautp-dev")
    STATIC_VERSION = os.getenv("STATIC_VERSION", "dev-20260519-02")
    SEND_FILE_MAX_AGE_DEFAULT = 0

    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "5432"))
    DB_NAME = os.getenv("DB_NAME", "PerfumeriaUTP")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "admin")

    raw_image_dir = os.getenv("PRODUCT_IMAGE_DIR", "app/views/static/images")
    PRODUCT_IMAGE_DIR = (BASE_DIR / raw_image_dir).resolve()
    PRODUCT_IMAGE_STATIC_PREFIX = os.getenv("PRODUCT_IMAGE_STATIC_PREFIX", "images")

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

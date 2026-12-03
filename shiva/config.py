"""Runtime configuration.

All business contact details and the administrator credential are supplied by the
operator; this module deliberately contains no invented company information.
"""
from __future__ import annotations

import os
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "static"
DEFAULT_DATA_DIR = ROOT / "data"

SECRET_KEY = os.environ.get("SECRET_KEY", "").encode("utf-8") or secrets.token_bytes(32)
SITE_URL = os.environ.get("SITE_URL", "").strip().rstrip("/")
PORT = int(os.environ.get("PORT", "8000"))
TRUST_PROXY_HEADERS = os.environ.get("TRUST_PROXY_HEADERS", "1") == "1"
MAX_BODY_BYTES = int(os.environ.get("MAX_BODY_BYTES", str(12 * 1024 * 1024)))
MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_BYTES", str(5 * 1024 * 1024)))
MAX_PHOTOS_PER_LISTING = 6
SESSION_TTL = 60 * 60 * 12
RATE_LIMIT_TEST_MODE = os.environ.get("SHIVA_TEST_MODE", "") == "1"

ADMIN_PASSWORD_HASH = os.environ.get("ADMIN_PASSWORD_HASH", "").strip()
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "").strip()
CONTACT_EMAIL_ENV = os.environ.get("SHIVA_CONTACT_EMAIL", "").strip()
CONTACT_WHATSAPP_ENV = os.environ.get("SHIVA_CONTACT_WHATSAPP", "").strip()
BUSINESS_EMAIL_ENV = os.environ.get("SHIVA_BUSINESS_EMAIL", "").strip()

SMTP_HOST = os.environ.get("SHIVA_SMTP_HOST", "").strip()
SMTP_PORT = int(os.environ.get("SHIVA_SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SHIVA_SMTP_USER", "").strip()
SMTP_PASSWORD = os.environ.get("SHIVA_SMTP_PASSWORD", "").strip()
SMTP_FROM = os.environ.get("SHIVA_SMTP_FROM", "").strip()
SMTP_STARTTLS = os.environ.get("SHIVA_SMTP_STARTTLS", "1") == "1"


def data_dir() -> Path:
    return Path(os.environ.get("SHIVA_DATA_DIR", str(DEFAULT_DATA_DIR))).resolve()


def database_path() -> Path:
    custom = os.environ.get("SHIVA_DB_PATH", "").strip()
    return Path(custom).resolve() if custom else data_dir() / "shiva.sqlite3"


def uploads_dir() -> Path:
    return data_dir() / "uploads"


def secure_cookies() -> bool:
    return SITE_URL.startswith("https://")

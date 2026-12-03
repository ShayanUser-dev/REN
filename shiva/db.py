"""SQLite storage for the SHIVA marketplace.

No demonstration listings, testimonials, or business contact details are seeded.
"""
from __future__ import annotations

import os
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterable, Iterator

from . import config


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def connect() -> sqlite3.Connection:
    path = config.database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=15, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 10000")
    return conn


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS listings (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    seller_name TEXT NOT NULL,
    seller_email TEXT NOT NULL,
    seller_whatsapp TEXT NOT NULL,
    seller_country TEXT NOT NULL,
    seller_type TEXT NOT NULL,
    hair_origin TEXT NOT NULL,
    hair_type TEXT NOT NULL,
    length_cm INTEGER NOT NULL,
    color TEXT NOT NULL,
    weight_grams INTEGER NOT NULL,
    hair_condition TEXT NOT NULL,
    processing_history TEXT NOT NULL,
    price_type TEXT NOT NULL,
    price_cents INTEGER,
    currency TEXT NOT NULL DEFAULT 'USD',
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    review_note TEXT NOT NULL DEFAULT '',
    reviewed_at TEXT,
    published_at TEXT,
    verification_status TEXT NOT NULL DEFAULT 'not_verified',
    verification_evidence TEXT NOT NULL DEFAULT '',
    contact_email_consent INTEGER NOT NULL DEFAULT 0,
    contact_whatsapp_consent INTEGER NOT NULL DEFAULT 0,
    inquiry_consent INTEGER NOT NULL DEFAULT 0,
    accuracy_consent INTEGER NOT NULL DEFAULT 0,
    manage_token_hash TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    view_count INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_listings_status_published ON listings(status, published_at DESC);
CREATE INDEX IF NOT EXISTS idx_listings_filters ON listings(status, hair_type, hair_origin, color);
CREATE INDEX IF NOT EXISTS idx_listings_length_weight ON listings(status, length_cm, weight_grams);

CREATE TABLE IF NOT EXISTS listing_photos (
    id TEXT PRIMARY KEY,
    listing_id TEXT NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    original_name TEXT NOT NULL,
    alt_text TEXT NOT NULL,
    content_type TEXT NOT NULL,
    position INTEGER NOT NULL DEFAULT 0,
    provenance TEXT NOT NULL DEFAULT 'Seller-submitted photograph',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_photos_listing ON listing_photos(listing_id, position);

CREATE TABLE IF NOT EXISTS inquiries (
    id TEXT PRIMARY KEY,
    listing_id TEXT REFERENCES listings(id) ON DELETE SET NULL,
    kind TEXT NOT NULL,
    sender_name TEXT NOT NULL,
    sender_email TEXT NOT NULL,
    subject TEXT NOT NULL,
    message TEXT NOT NULL,
    buyer_consent INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'new',
    created_at TEXT NOT NULL,
    ip_hash TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_inquiries_listing ON inquiries(listing_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_inquiries_status ON inquiries(status, created_at DESC);

CREATE TABLE IF NOT EXISTS reports (
    id TEXT PRIMARY KEY,
    listing_id TEXT NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
    reason TEXT NOT NULL,
    details TEXT NOT NULL,
    reporter_email TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'new',
    created_at TEXT NOT NULL,
    ip_hash TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_reports_status ON reports(status, created_at DESC);

CREATE TABLE IF NOT EXISTS categories (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    slug TEXT NOT NULL,
    label TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 1,
    is_system INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    UNIQUE(kind, slug)
);
CREATE INDEX IF NOT EXISTS idx_categories_kind ON categories(kind, active, sort_order);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_sessions (
    token_hash TEXT PRIMARY KEY,
    csrf_secret TEXT NOT NULL,
    expires_at INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON admin_sessions(expires_at);
"""

SYSTEM_CATEGORIES: tuple[tuple[str, str, str, int], ...] = (
    ("hair_type", "raw", "Raw Hair", 10),
    ("hair_type", "virgin", "Virgin Hair", 20),
    ("hair_type", "remy", "Remy Hair", 30),
    ("hair_type", "bulk", "Bulk Hair", 40),
    ("hair_type", "extensions", "Hair Extensions", 50),
    ("origin", "iranian", "Iranian", 10),
    ("color", "natural-black", "Natural Black", 10),
    ("color", "dark-brown", "Dark Brown", 20),
    ("color", "medium-brown", "Medium Brown", 30),
    ("color", "light-brown", "Light Brown", 40),
    ("color", "blonde", "Blonde", 50),
    ("color", "other", "Other", 60),
)


def init_db() -> None:
    config.data_dir().mkdir(parents=True, exist_ok=True)
    config.uploads_dir().mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(config.data_dir(), 0o700)
        os.chmod(config.uploads_dir(), 0o700)
    except OSError:
        pass
    with get_db() as conn:
        conn.executescript("PRAGMA journal_mode = WAL;" + SCHEMA)
        now = utc_now()
        for kind, slug, label, order in SYSTEM_CATEGORIES:
            conn.execute(
                """INSERT OR IGNORE INTO categories
                   (id, kind, slug, label, sort_order, active, is_system, created_at)
                   VALUES (?, ?, ?, ?, ?, 1, 1, ?)""",
                (f"{kind}-{slug}", kind, slug, label, order, now),
            )


def get_setting(conn: sqlite3.Connection, key: str) -> str:
    env_fallbacks = {
        "public_email": config.CONTACT_EMAIL_ENV,
        "public_whatsapp": config.CONTACT_WHATSAPP_ENV,
        "business_email": config.BUSINESS_EMAIL_ENV,
    }
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else env_fallbacks.get(key, "")


def set_setting(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        """INSERT INTO settings(key, value, updated_at) VALUES (?, ?, ?)
           ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at""",
        (key, value, utc_now()),
    )


def category_options(conn: sqlite3.Connection, kind: str, include_inactive: bool = False) -> list[sqlite3.Row]:
    where = "kind = ?" + ("" if include_inactive else " AND active = 1")
    return list(
        conn.execute(
            f"SELECT * FROM categories WHERE {where} ORDER BY sort_order, label",
            (kind,),
        ).fetchall()
    )


def category_label(conn: sqlite3.Connection, kind: str, slug: str) -> str:
    row = conn.execute("SELECT label FROM categories WHERE kind = ? AND slug = ?", (kind, slug)).fetchone()
    return row["label"] if row else slug.replace("-", " ").title()


def active_category_slugs(conn: sqlite3.Connection, kind: str) -> set[str]:
    return {row["slug"] for row in category_options(conn, kind)}


def listing(conn: sqlite3.Connection, listing_id: str, approved_only: bool = True) -> sqlite3.Row | None:
    sql = "SELECT * FROM listings WHERE id = ?"
    params: list[Any] = [listing_id]
    if approved_only:
        sql += " AND status = 'approved'"
    return conn.execute(sql, params).fetchone()


def listing_by_manage_hash(conn: sqlite3.Connection, token_hash: str) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM listings WHERE manage_token_hash = ?", (token_hash,)).fetchone()


def photos(conn: sqlite3.Connection, listing_id: str) -> list[sqlite3.Row]:
    return list(
        conn.execute(
            "SELECT * FROM listing_photos WHERE listing_id = ? ORDER BY position, created_at",
            (listing_id,),
        ).fetchall()
    )


def marketplace_stats(conn: sqlite3.Connection) -> dict[str, int]:
    rows = conn.execute("SELECT status, COUNT(*) AS n FROM listings GROUP BY status").fetchall()
    counts = {row["status"]: row["n"] for row in rows}
    inquiries = conn.execute("SELECT COUNT(*) AS n FROM inquiries").fetchone()["n"]
    open_reports = conn.execute("SELECT COUNT(*) AS n FROM reports WHERE status = 'new'").fetchone()["n"]
    photos_count = conn.execute("SELECT COUNT(*) AS n FROM listing_photos").fetchone()["n"]
    return {
        "approved": counts.get("approved", 0),
        "pending": counts.get("pending", 0),
        "rejected": counts.get("rejected", 0),
        "removed": counts.get("removed", 0),
        "total": sum(counts.values()),
        "inquiries": inquiries,
        "open_reports": open_reports,
        "photos": photos_count,
    }


def approved_origins(conn: sqlite3.Connection) -> list[str]:
    return [
        row["hair_origin"]
        for row in conn.execute(
            "SELECT DISTINCT hair_origin FROM listings WHERE status = 'approved' ORDER BY hair_origin"
        ).fetchall()
    ]


def save_admin_session(conn: sqlite3.Connection, token_hash: str, csrf_secret: str, expires_at: int) -> None:
    conn.execute("DELETE FROM admin_sessions WHERE expires_at < ?", (int(time.time()),))
    conn.execute(
        "INSERT INTO admin_sessions(token_hash, csrf_secret, expires_at, created_at) VALUES (?, ?, ?, ?)",
        (token_hash, csrf_secret, expires_at, utc_now()),
    )


def admin_session(conn: sqlite3.Connection, token_hash: str) -> sqlite3.Row | None:
    now = int(time.time())
    return conn.execute(
        "SELECT * FROM admin_sessions WHERE token_hash = ? AND expires_at > ?",
        (token_hash, now),
    ).fetchone()


def delete_admin_session(conn: sqlite3.Connection, token_hash: str) -> None:
    conn.execute("DELETE FROM admin_sessions WHERE token_hash = ?", (token_hash,))


def row_dict(row: sqlite3.Row | None) -> dict[str, Any]:
    return dict(row) if row else {}

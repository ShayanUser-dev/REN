"""Authentication, anti-abuse, and input-safety helpers."""
from __future__ import annotations

import base64
import hashlib
import hmac
import math
import re
import secrets
import time
import unicodedata
from collections import defaultdict, deque
from threading import Lock

from . import config

PBKDF2_ITERATIONS = 260_000
FORM_TOKEN_MAX_AGE = 60 * 60
FORM_TOKEN_MIN_AGE = 1
EMAIL_RE = re.compile(r"^[^\s@<>]+@[^\s@<>]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^[+]?[0-9][0-9 ()-]{5,24}$")
SLUG_RE = re.compile(r"[^a-z0-9]+")

_rate_lock = Lock()
_rate_events: dict[str, deque[float]] = defaultdict(deque)


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def make_password_hash(password: str, iterations: int = PBKDF2_ITERATIONS) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${b64(salt)}${b64(digest)}"


def verify_password_hash(encoded: str, password: str) -> bool:
    try:
        algorithm, raw_iterations, raw_salt, raw_digest = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(raw_iterations)
        if iterations < 100_000 or iterations > 1_000_000:
            return False
        salt, expected = unb64(raw_salt), unb64(raw_digest)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def admin_auth_enabled() -> bool:
    return bool(config.ADMIN_PASSWORD_HASH or config.ADMIN_PASSWORD)


def verify_admin_password(password: str) -> bool:
    if config.ADMIN_PASSWORD_HASH:
        return verify_password_hash(config.ADMIN_PASSWORD_HASH, password)
    if config.ADMIN_PASSWORD:
        return hmac.compare_digest(password, config.ADMIN_PASSWORD)
    return False


def random_token(bytes_length: int = 32) -> str:
    return secrets.token_urlsafe(bytes_length)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def new_id(prefix: str = "") -> str:
    value = secrets.token_hex(12)
    return f"{prefix}{value}" if prefix else value


def csrf_token() -> str:
    return random_token(24)


def csrf_matches(expected: str, supplied: str) -> bool:
    return bool(expected and supplied and hmac.compare_digest(expected, supplied))


def make_form_token(age_seconds: int = 0) -> str:
    timestamp = str(int(time.time()) - max(0, int(age_seconds)))
    signature = hmac.new(config.SECRET_KEY, timestamp.encode("ascii"), hashlib.sha256).hexdigest()[:24]
    return f"{timestamp}.{signature}"


def validate_form_token(token: str, min_age: int = FORM_TOKEN_MIN_AGE) -> bool:
    try:
        raw_timestamp, signature = token.split(".", 1)
        timestamp = int(raw_timestamp)
    except (ValueError, TypeError):
        return False
    expected = hmac.new(config.SECRET_KEY, raw_timestamp.encode("ascii"), hashlib.sha256).hexdigest()[:24]
    if not hmac.compare_digest(signature, expected):
        return False
    age = int(time.time()) - timestamp
    return min_age <= age <= FORM_TOKEN_MAX_AGE and age > -60


def rate_limited(key: str, limit: int, window_seconds: int) -> bool:
    """Return True when the caller has exceeded a sliding-window limit."""
    if config.RATE_LIMIT_TEST_MODE:
        return False
    now = time.monotonic()
    with _rate_lock:
        events = _rate_events[key]
        while events and events[0] <= now - window_seconds:
            events.popleft()
        if len(events) >= limit:
            return True
        events.append(now)
        # Keep memory bounded if an operator uses a very large window.
        if len(_rate_events) > 20_000:
            stale = [k for k, q in _rate_events.items() if not q or q[-1] < now - 7200]
            for k in stale[:5_000]:
                _rate_events.pop(k, None)
        return False


def clear_rate_limits() -> None:
    with _rate_lock:
        _rate_events.clear()


def clean_text(value: str, max_length: int = 5000) -> str:
    value = unicodedata.normalize("NFC", str(value or ""))
    value = "".join(ch for ch in value if ch in "\n\r\t" or (ord(ch) >= 32 and ord(ch) != 127))
    return value.strip()[:max_length]


def one_line(value: str, max_length: int = 200) -> str:
    return " ".join(clean_text(value, max_length).split())[:max_length]


def valid_email(value: str) -> bool:
    value = value.strip()
    return len(value) <= 254 and bool(EMAIL_RE.match(value)) and ".." not in value


def valid_phone(value: str) -> bool:
    value = value.strip()
    return bool(PHONE_RE.match(value)) and sum(ch.isdigit() for ch in value) >= 7


def slugify(value: str) -> str:
    return SLUG_RE.sub("-", value.lower()).strip("-")[:80]


def to_int(value: str, minimum: int = 0, maximum: int = 10**9) -> int | None:
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    return number if minimum <= number <= maximum else None


def parse_decimal_cents(value: str) -> int | None:
    from decimal import Decimal, InvalidOperation

    raw = one_line(value, 30).replace(",", "")
    if not raw:
        return None
    try:
        amount = Decimal(raw)
    except InvalidOperation:
        return None
    if not math.isfinite(float(amount)) or amount < 0 or amount > Decimal("999999999.99"):
        return None
    return int((amount * 100).to_integral_value())


def mask_contact(value: str) -> str:
    if "@" in value:
        name, _, domain = value.partition("@")
        return f"{name[:1]}***@{domain}"
    if len(value) > 5:
        return f"{value[:3]}***{value[-2:]}"
    return "***"

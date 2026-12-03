"""Seller-photo validation and protected local storage.

Only raster images are accepted. SVG is intentionally rejected because it can
contain active content. Browser-side canvas optimization is applied before
upload; the server independently checks signatures, dimensions, size and count.
"""
from __future__ import annotations

import re
import secrets
import struct
from pathlib import Path

from . import config
from .http import HTTPError, Upload

SAFE_MEDIA_NAME = re.compile(r"^[a-f0-9]{32}\.(?:jpg|png|webp)$")
MAX_DIMENSION = 5000


def _jpeg_dimensions(data: bytes) -> tuple[int, int] | None:
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return None
    offset = 2
    while offset + 9 < len(data):
        if data[offset] != 0xFF:
            offset += 1
            continue
        marker = data[offset + 1]
        offset += 2
        if marker in (0xD8, 0xD9, 0x01) or 0xD0 <= marker <= 0xD7:
            continue
        if offset + 2 > len(data):
            break
        length = struct.unpack(">H", data[offset : offset + 2])[0]
        if length < 2 or offset + length > len(data):
            break
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            if offset + 7 <= len(data):
                height, width = struct.unpack(">HH", data[offset + 3 : offset + 7])
                return width, height
            break
        offset += length
    return None


def _png_dimensions(data: bytes) -> tuple[int, int] | None:
    if len(data) >= 24 and data[8:16] == b"\x89PNG\r\n\x1a\n":
        width, height = struct.unpack(">II", data[16:24])
        return width, height
    return None


def _webp_dimensions(data: bytes) -> tuple[int, int] | None:
    if not (len(data) >= 30 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
        return None
    chunk = data[12:16]
    if chunk == b"VP8X":
        width = 1 + int.from_bytes(data[24:27], "little")
        height = 1 + int.from_bytes(data[27:30], "little")
        return width, height
    if chunk == b"VP8 ":
        start = data.find(b"\x9d\x01\x2a", 20)
        if start > 0 and start + 7 <= len(data):
            width = struct.unpack("<H", data[start + 3 : start + 5])[0] & 0x3FFF
            height = struct.unpack("<H", data[start + 5 : start + 7])[0] & 0x3FFF
            return width, height
    if chunk == b"VP8L" and len(data) >= 25:
        bits = int.from_bytes(data[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    return None


def image_signature(data: bytes) -> tuple[str, str, tuple[int, int] | None] | None:
    if len(data) < 12:
        return None
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg", "image/jpeg", _jpeg_dimensions(data)
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png", "image/png", _png_dimensions(data)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp", "image/webp", _webp_dimensions(data)
    return None


def validate_upload(upload: Upload) -> tuple[str, str, bytes]:
    data = upload.data
    if not data:
        raise HTTPError(400, "An uploaded photograph was empty")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise HTTPError(413, "A photograph exceeds the upload size limit")
    signature = image_signature(data)
    if not signature:
        raise HTTPError(400, "Photographs must be JPEG, PNG, or WebP files")
    extension, content_type, dimensions = signature
    if dimensions and (max(dimensions) > MAX_DIMENSION or min(dimensions) < 1):
        raise HTTPError(400, "A photograph has unsupported dimensions")
    return extension, content_type, data


def save_upload(data: bytes, extension: str) -> str:
    config.uploads_dir().mkdir(parents=True, exist_ok=True)
    filename = f"{secrets.token_hex(16)}.{extension}"
    target = config.uploads_dir() / filename
    temp = config.uploads_dir() / f".{filename}.tmp"
    temp.write_bytes(data)
    try:
        temp.chmod(0o600)
    except OSError:
        pass
    temp.replace(target)
    return filename


def delete_upload(filename: str) -> None:
    if not SAFE_MEDIA_NAME.match(filename):
        return
    target = (config.uploads_dir() / filename).resolve()
    try:
        target.relative_to(config.uploads_dir().resolve())
    except ValueError:
        return
    try:
        target.unlink()
    except FileNotFoundError:
        pass


def media_url(filename: str) -> str:
    return f"/media/{filename}" if SAFE_MEDIA_NAME.match(filename) else "/static/editorial/placeholder-listing.svg"


def placeholder_url() -> str:
    return "/static/editorial/placeholder-listing.svg"

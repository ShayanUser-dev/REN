"""Server-side validation and display formatting."""
from __future__ import annotations

import html
from datetime import datetime
from decimal import Decimal
from typing import Any

from . import assets, db, security
from .http import FormData, HTTPError

SELLER_TYPES = (
    ("individual", "Individual Seller"),
    ("collector", "Hair Collector"),
    ("wholesale", "Wholesale Supplier"),
    ("extensions", "Hair Extension Professional"),
    ("salon", "Hair Salon"),
    ("manufacturer", "Manufacturer"),
)
CONDITIONS = (
    ("untreated", "Never chemically treated (seller-declared)"),
    ("washed", "Washed only (seller-declared)"),
    ("minimal", "Minimally processed (seller-declared)"),
    ("processed", "Processed (seller-declared)"),
    ("unsure", "Unsure / not stated"),
)
PRICE_TYPES = (
    ("fixed", "Fixed Price"),
    ("negotiable", "Negotiable"),
    ("contact", "Contact for Price"),
)
CURRENCIES = ("USD", "EUR", "GBP", "AED", "IRR")
LENGTH_BUCKETS = (
    ("30-40", "30–40 cm", 30, 40),
    ("40-50", "40–50 cm", 40, 50),
    ("50-60", "50–60 cm", 50, 60),
    ("60-70", "60–70 cm", 60, 70),
    ("70-80", "70–80 cm", 70, 80),
    ("80-plus", "80 cm+", 80, 10**9),
)
WEIGHT_BUCKETS = (
    ("under-100", "Under 100g", 0, 100),
    ("100-500", "100g–500g", 100, 500),
    ("500-1kg", "500g–1kg", 500, 1000),
    ("1-5kg", "1–5kg", 1000, 5000),
    ("5-10kg", "5–10kg", 5000, 10000),
    ("10kg-plus", "10kg+", 10000, 10**9),
)
SORT_OPTIONS = (
    ("recent", "Recently Added"),
    ("price-low", "Lowest Price"),
    ("price-high", "Highest Price"),
    ("length", "Longest Hair"),
    ("weight", "Largest Available Quantity"),
)
INQUIRY_TYPES = (
    ("general", "General enquiry"),
    ("buyer", "Buyer sourcing enquiry"),
    ("seller", "Seller enquiry"),
    ("business", "Business enquiry"),
)
REPORT_REASONS = (
    ("misleading", "Misleading information"),
    ("photos", "Photograph concern"),
    ("contact", "Contact or impersonation concern"),
    ("prohibited", "Prohibited or suspicious content"),
    ("other", "Other"),
)
VERIFICATION_STATUSES = (
    ("not_verified", "Not independently verified"),
    ("pending", "Verification pending"),
    ("verified", "Independently verified — evidence on file"),
)


def e(value: Any) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def choices(values: tuple[tuple[str, str], ...], slug: str) -> str:
    return dict(values).get(slug, slug.replace("-", " ").replace("_", " ").title())


def checkbox(form: FormData, name: str) -> bool:
    return form.get(name).lower() in {"1", "on", "yes", "true"}


def _required(value: str, label: str, errors: dict[str, str], minimum: int = 2) -> str:
    value = security.one_line(value, 5000)
    if len(value) < minimum:
        errors.setdefault("_form", f"{label} is required.")
        return value
    return value


def _active_choice(
    conn, kind: str, value: str, label: str, errors: dict[str, str]
) -> str:
    allowed = db.active_category_slugs(conn, kind)
    value = security.one_line(value, 100).lower()
    if value not in allowed:
        errors[label] = "Choose a valid option."
    return value


def parse_listing_form(form: FormData, conn) -> tuple[dict[str, Any], dict[str, str], list[dict[str, Any]]]:
    errors: dict[str, str] = {}
    data: dict[str, Any] = {}

    data["title"] = security.one_line(form.get("title"), 110)
    if not data["title"]:
        # A derived title is still factual and seller-declared.
        data["title"] = "Natural human hair listing"
    if len(data["title"]) > 110:
        errors["title"] = "Keep the title under 110 characters."

    data["seller_name"] = security.one_line(form.get("full_name"), 120)
    if len(data["seller_name"]) < 2:
        errors["full_name"] = "Enter your full name."
    data["seller_email"] = security.one_line(form.get("email"), 254).lower()
    if not security.valid_email(data["seller_email"]):
        errors["email"] = "Enter a valid email address."
    data["seller_whatsapp"] = security.one_line(form.get("whatsapp"), 40)
    if not security.valid_phone(data["seller_whatsapp"]):
        errors["whatsapp"] = "Enter a valid WhatsApp number using digits and country code."
    data["seller_country"] = security.one_line(form.get("country"), 100)
    if len(data["seller_country"]) < 2:
        errors["country"] = "Enter your country."
    data["seller_type"] = security.one_line(form.get("seller_type"), 50).lower()
    if data["seller_type"] not in dict(SELLER_TYPES):
        errors["seller_type"] = "Choose a seller type."

    data["hair_origin"] = _active_choice(conn, "origin", form.get("hair_origin"), "hair_origin", errors)
    data["hair_type"] = _active_choice(conn, "hair_type", form.get("hair_type"), "hair_type", errors)
    data["color"] = _active_choice(conn, "color", form.get("color"), "color", errors)

    length = security.to_int(form.get("length_cm"), 10, 200)
    if length is None:
        errors["length_cm"] = "Enter a length between 10 and 200 cm."
    data["length_cm"] = length or 0
    weight = security.to_int(form.get("weight_grams"), 1, 1_000_000)
    if weight is None:
        errors["weight_grams"] = "Enter an available weight between 1g and 1,000kg."
    data["weight_grams"] = weight or 0

    data["hair_condition"] = security.one_line(form.get("condition"), 40).lower()
    if data["hair_condition"] not in dict(CONDITIONS):
        errors["condition"] = "Choose a condition."
    data["processing_history"] = security.clean_text(form.get("processing_history"), 1500)
    if len(data["processing_history"]) < 10:
        errors["processing_history"] = "Describe washing, chemical treatment, or state that it is unknown."
    data["description"] = security.clean_text(form.get("description"), 4000)
    if len(data["description"]) < 20:
        errors["description"] = "Add at least 20 characters of additional description."

    data["price_type"] = security.one_line(form.get("price_type"), 30).lower()
    if data["price_type"] not in dict(PRICE_TYPES):
        errors["price_type"] = "Choose a price type."
    data["currency"] = security.one_line(form.get("currency"), 5).upper()
    if data["currency"] not in CURRENCIES:
        data["currency"] = "USD"
    raw_price = form.get("price")
    price_cents = security.parse_decimal_cents(raw_price) if raw_price.strip() else None
    if data["price_type"] == "fixed" and (price_cents is None or price_cents <= 0):
        errors["price"] = "Enter a positive asking price for a fixed-price listing."
    if data["price_type"] == "negotiable" and raw_price.strip() and price_cents is None:
        errors["price"] = "Enter a valid optional indicative price."
    if data["price_type"] == "contact":
        price_cents = None
    data["price_cents"] = price_cents

    data["contact_email_consent"] = int(checkbox(form, "show_email"))
    data["contact_whatsapp_consent"] = int(checkbox(form, "show_whatsapp"))
    data["inquiry_consent"] = int(checkbox(form, "inquiry_consent"))
    data["accuracy_consent"] = int(checkbox(form, "accuracy_consent"))
    if not data["inquiry_consent"]:
        errors["inquiry_consent"] = "Consent is required so buyer inquiries can be shown to you privately."
    if not data["accuracy_consent"]:
        errors["accuracy_consent"] = "Please confirm the accuracy declaration."
    if data["contact_email_consent"] and not data["seller_email"]:
        errors["email"] = "A valid email is required for email contact."

    uploads = form.files("photos")
    if len(uploads) > config_max_photos():
        raise HTTPError(400, "Too many photographs")
    prepared: list[dict[str, Any]] = []
    for index, upload in enumerate(uploads):
        try:
            extension, content_type, photo_bytes = assets.validate_upload(upload)
        except HTTPError as exc:
            errors["photos"] = exc.detail
            continue
        prepared.append(
            {
                "extension": extension,
                "content_type": content_type,
                "data": photo_bytes,
                "original_name": security.one_line(upload.filename, 120) or f"photograph-{index + 1}",
                "position": index,
            }
        )
    return data, errors, prepared


def config_max_photos() -> int:
    from . import config

    return config.MAX_PHOTOS_PER_LISTING


def parse_contact_form(form: FormData) -> tuple[dict[str, Any], dict[str, str]]:
    errors: dict[str, str] = {}
    data = {
        "sender_name": security.one_line(form.get("name"), 120),
        "sender_email": security.one_line(form.get("email"), 254).lower(),
        "inquiry_type": security.one_line(form.get("inquiry_type"), 30).lower(),
        "subject": security.one_line(form.get("subject"), 140),
        "message": security.clean_text(form.get("message"), 4000),
        "buyer_consent": int(checkbox(form, "reply_consent")),
    }
    if len(data["sender_name"]) < 2:
        errors["name"] = "Enter your name."
    if not security.valid_email(data["sender_email"]):
        errors["email"] = "Enter a valid email address."
    if data["inquiry_type"] not in dict(INQUIRY_TYPES):
        errors["inquiry_type"] = "Choose an enquiry type."
    if len(data["message"]) < 20:
        errors["message"] = "Write at least 20 characters."
    if not data["buyer_consent"]:
        errors["reply_consent"] = "Please consent to the use of your reply details for this enquiry."
    if not data["subject"]:
        data["subject"] = choices(INQUIRY_TYPES, data["inquiry_type"])
    return data, errors


def parse_listing_inquiry(form: FormData) -> tuple[dict[str, Any], dict[str, str]]:
    errors: dict[str, str] = {}
    data = {
        "sender_name": security.one_line(form.get("name"), 120),
        "sender_email": security.one_line(form.get("email"), 254).lower(),
        "subject": "Marketplace listing enquiry",
        "message": security.clean_text(form.get("message"), 4000),
        "buyer_consent": int(checkbox(form, "reply_consent")),
    }
    if len(data["sender_name"]) < 2:
        errors["name"] = "Enter your name."
    if not security.valid_email(data["sender_email"]):
        errors["email"] = "Enter a valid email address."
    if len(data["message"]) < 20:
        errors["message"] = "Write at least 20 characters."
    if not data["buyer_consent"]:
        errors["reply_consent"] = "Consent is required so the seller can reply to you directly."
    data["inquiry_type"] = "buyer"
    return data, errors


def parse_report_form(form: FormData) -> tuple[dict[str, Any], dict[str, str]]:
    errors: dict[str, str] = {}
    data = {
        "reason": security.one_line(form.get("reason"), 40).lower(),
        "details": security.clean_text(form.get("details"), 3000),
        "reporter_email": security.one_line(form.get("reporter_email"), 254).lower(),
    }
    if data["reason"] not in dict(REPORT_REASONS):
        errors["reason"] = "Choose a reason."
    if len(data["details"]) < 10:
        errors["details"] = "Add at least 10 characters explaining the concern."
    if data["reporter_email"] and not security.valid_email(data["reporter_email"]):
        errors["reporter_email"] = "Enter a valid email address or leave this blank."
    return data, errors


def parse_category_form(form: FormData) -> tuple[dict[str, Any], dict[str, str]]:
    errors: dict[str, str] = {}
    kind = security.one_line(form.get("kind"), 30).lower()
    label = security.one_line(form.get("label"), 80)
    slug = security.slugify(form.get("slug") or label)
    order = security.to_int(form.get("sort_order", "0"), 0, 9999)
    if kind not in {"hair_type", "origin", "color"}:
        errors["kind"] = "Choose a valid category type."
    if len(label) < 2:
        errors["label"] = "Enter a category label."
    if not slug:
        errors["label"] = "Enter a category label with letters or numbers."
    if order is None:
        errors["sort_order"] = "Enter a non-negative sort order."
    return {"kind": kind, "label": label, "slug": slug, "sort_order": order or 0}, errors


def parse_settings_form(form: FormData) -> tuple[dict[str, str], dict[str, str]]:
    errors: dict[str, str] = {}
    values = {
        "public_email": security.one_line(form.get("public_email"), 254),
        "public_whatsapp": security.one_line(form.get("public_whatsapp"), 40),
        "business_email": security.one_line(form.get("business_email"), 254),
    }
    for key in ("public_email", "business_email"):
        if values[key] and not security.valid_email(values[key]):
            errors[key] = "Enter a valid email address or leave blank."
    if values["public_whatsapp"] and not security.valid_phone(values["public_whatsapp"]):
        errors["public_whatsapp"] = "Enter a valid number or leave blank."
    return values, errors


def format_price(row: Any) -> str:
    price_type = row["price_type"] if isinstance(row, dict) or hasattr(row, "keys") else "contact"
    cents = row["price_cents"]
    currency = row["currency"]
    label = choices(PRICE_TYPES, price_type)
    if price_type == "contact" or cents is None:
        return label
    amount = (Decimal(int(cents)) / Decimal(100)).quantize(Decimal("0.01"))
    return f"{currency} {amount:,.2f}" + (" · Negotiable" if price_type == "negotiable" else "")


def format_weight(grams: int) -> str:
    grams = int(grams or 0)
    if grams < 1000:
        return f"{grams} g"
    return f"{Decimal(grams) / Decimal(1000):,.2f} kg"


def format_date(value: str | None) -> str:
    if not value:
        return "Not published"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.strftime("%d %b %Y")
    except ValueError:
        return "Not published"


def paragraphs(value: str) -> str:
    chunks = [e(part.strip()) for part in str(value or "").splitlines() if part.strip()]
    return "".join(f"<p>{part}</p>" for part in chunks) or "<p>Not provided.</p>"


def nl2br(value: str) -> str:
    return e(value).replace("\n", "<br>")


def excerpt(value: str, length: int = 160) -> str:
    text = " ".join(security.clean_text(value, 4000).split())
    return text if len(text) <= length else text[: length - 1].rsplit(" ", 1)[0] + "…"


def selected(current: str, value: str) -> str:
    return " selected" if current == value else ""


def checked(value: Any) -> str:
    return " checked" if value else ""

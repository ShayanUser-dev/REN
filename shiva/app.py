"""SHIVA HAIR COMPANY ASGI application and route handlers."""
from __future__ import annotations

import hashlib
import hmac
import html
import logging
import math
import re
import smtplib
import ssl
import time
import urllib.parse
from email.message import EmailMessage
from typing import Any, Mapping

from . import admin_pages, assets, config, db, forms, pages, security, views
from .http import ASGIApp, HTTPError, RedirectResponse, Request, Response

logger = logging.getLogger("shiva.app")
PER_PAGE = 12
SESSION_COOKIE = "shiva_admin"


class MarketplaceApp(ASGIApp):
    async def _dispatch(self, request: Request) -> Response:
        if not request.path.startswith(("/static/", "/media/", "/favicon.ico")):
            with db.get_db() as conn:
                _load_context(conn, request)
        return await super()._dispatch(request)


app = MarketplaceApp("SHIVA HAIR COMPANY")
app.on_startup(db.init_db)


def _load_context(conn, request: Request) -> None:
    request.state["settings"] = {
        key: db.get_setting(conn, key)
        for key in ("public_email", "public_whatsapp", "business_email")
    }
    labels: dict[str, dict[str, str]] = {"hair_type": {}, "origin": {}, "color": {}}
    options: dict[str, list[tuple[str, str]]] = {"hair_type": [], "origin": [], "color": []}
    for kind in labels:
        for row in db.category_options(conn, kind, include_inactive=True):
            labels[kind][row["slug"]] = row["label"]
            if row["active"]:
                options[kind].append((row["slug"], row["label"]))
    # Stable fallbacks keep old records readable if a category is renamed.
    for slug, label in (("raw", "Raw Hair"), ("virgin", "Virgin Hair"), ("remy", "Remy Hair"), ("bulk", "Bulk Hair"), ("extensions", "Hair Extensions")):
        labels["hair_type"].setdefault(slug, label)
    labels["origin"].setdefault("iranian", "Iranian")
    for slug, label in (("natural-black", "Natural Black"), ("dark-brown", "Dark Brown"), ("medium-brown", "Medium Brown"), ("light-brown", "Light Brown"), ("blonde", "Blonde"), ("other", "Other")):
        labels["color"].setdefault(slug, label)
    if not any(slug == "iranian" for slug, _ in options["origin"]):
        options["origin"].insert(0, ("iranian", "Iranian"))
    request.state["labels"] = labels
    request.state["options"] = options


def labels_for(request: Request) -> Mapping[str, Mapping[str, str]]:
    return request.state.get("labels", {"hair_type": {}, "origin": {}, "color": {}})


def options_for(request: Request) -> Mapping[str, list[tuple[str, str]]]:
    return request.state.get("options", {"hair_type": [], "origin": [], "color": []})


def with_query(path: str, **values: Any) -> str:
    pairs = [(key, str(value)) for key, value in values.items() if value is not None]
    suffix = urllib.parse.urlencode(pairs)
    return f"{path}{'&' if '?' in path else '?'}{suffix}" if suffix else path


def html_response(content: str, status: int = 200) -> Response:
    return Response(content, status=status)


def error_response(request: Request, status: int, message: str) -> Response:
    body = (
        '<section class="narrow-page"><span class="eyebrow">Request status</span>'
        f'<h1>{status}</h1><p>{forms.e(message)}</p>'
        '<div class="button-row"><a class="button button--primary" href="/">Return Home</a>'
        '<a class="button button--outline" href="/contact">Contact</a></div></section>'
    )
    return html_response(
        views.layout(
            request,
            title=f"Status {status}",
            description="A SHIVA request could not be completed.",
            body=body,
            noindex=True,
        ),
        status,
    )


def not_found(request: Request) -> Response:
    return html_response(pages.not_found(request), 404)


def application_error(request: Request, exc: Exception) -> Response:
    status = getattr(exc, "status", 500)
    if status == 404:
        return not_found(request)
    if status >= 500 or status == 500:
        logger.exception("Request failed", exc_info=exc)
        message = "An unexpected error occurred. Please try again."
    else:
        message = str(getattr(exc, "detail", "Request could not be completed"))
    return error_response(request, status, message)


app.not_found_handler = not_found
app.error_handler = application_error


def public_guard(request: Request, action: str, limit: int = 8, window: int = 600) -> str:
    form = request.form
    if security.rate_limited(f"{request.client_ip}:{action}", limit, window):
        return "rate"
    if form.get("website") or not security.validate_form_token(form.get("form_token")):
        return "invalid"
    return ""


def guard_redirect(path: str, reason: str) -> Response:
    return RedirectResponse(with_query(path, error="rate-limit" if reason == "rate" else "validation"))


def ip_hash(request: Request) -> str:
    return hmac.new(config.SECRET_KEY, request.client_ip.encode("utf-8"), hashlib.sha256).hexdigest()[:32]


def current_admin(request: Request):
    cached = request.state.get("admin_session")
    if cached is not None:
        return cached
    token = request.cookie(SESSION_COOKIE)
    if not token:
        return None
    with db.get_db() as conn:
        session = db.admin_session(conn, security.token_hash(token))
    request.state["admin_session"] = session
    return session


def admin_or_redirect(request: Request):
    session = current_admin(request)
    if session is None:
        return None, RedirectResponse("/admin/login?notice=login-required")
    return session, None


def csrf_valid(request: Request, session) -> bool:
    return security.csrf_matches(
        views.rget(session, "csrf_secret"), request.form.get("csrf_token")
    )


def csrf_redirect() -> Response:
    return RedirectResponse("/admin?error=csrf")


def external_redirect(target: str, scheme: str, host: str | None = None) -> Response:
    if any(ch in target for ch in "\r\n\x00"):
        raise HTTPError(400, "Invalid redirect target")
    parsed = urllib.parse.urlparse(target)
    if parsed.scheme != scheme or (host and parsed.netloc != host):
        raise HTTPError(400, "Invalid redirect target")
    response = Response("", status=302, content_type="text/plain; charset=utf-8")
    response.add_header("Location", target)
    return response


def like_pattern(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def parse_filters(request: Request, conn) -> dict[str, str]:
    allowed_types = {slug for slug, _ in options_for(request)["hair_type"]}
    allowed_colors = {slug for slug, _ in options_for(request)["color"]}
    supported_origins = set(db.approved_origins(conn)) | {"iranian"}
    length_keys = {slug for slug, _, _, _ in forms.LENGTH_BUCKETS}
    weight_keys = {slug for slug, _, _, _ in forms.WEIGHT_BUCKETS}
    price_keys = {slug for slug, _ in forms.PRICE_TYPES}
    sort_keys = {slug for slug, _ in forms.SORT_OPTIONS}
    return {
        "q": security.one_line(request.query("q"), 100),
        "hair_type": request.query("hair_type") if request.query("hair_type") in allowed_types else "",
        "origin": request.query("origin") if request.query("origin") in supported_origins else "",
        "length": request.query("length") if request.query("length") in length_keys else "",
        "color": request.query("color") if request.query("color") in allowed_colors else "",
        "weight": request.query("weight") if request.query("weight") in weight_keys else "",
        "price_type": request.query("price_type") if request.query("price_type") in price_keys else "",
        "sort": request.query("sort") if request.query("sort") in sort_keys else "recent",
    }


def filter_sql(filters: Mapping[str, str]) -> tuple[str, list[Any]]:
    where = ["l.status = 'approved'"]
    params: list[Any] = []
    if filters.get("hair_type"):
        where.append("l.hair_type = ?")
        params.append(filters["hair_type"])
    if filters.get("origin"):
        where.append("l.hair_origin = ?")
        params.append(filters["origin"])
    if filters.get("color"):
        where.append("l.color = ?")
        params.append(filters["color"])
    if filters.get("price_type"):
        where.append("l.price_type = ?")
        params.append(filters["price_type"])
    for key, buckets, column in (
        ("length", forms.LENGTH_BUCKETS, "l.length_cm"),
        ("weight", forms.WEIGHT_BUCKETS, "l.weight_grams"),
    ):
        selected = filters.get(key)
        if selected:
            bucket = next(item for item in buckets if item[0] == selected)
            where.append(f"{column} >= ? AND {column} < ?")
            params.extend([bucket[2], bucket[3]])
    if filters.get("q"):
        pattern = like_pattern(filters["q"])
        where.append(
            "(l.title LIKE ? ESCAPE '\\' OR l.description LIKE ? ESCAPE '\\' OR "
            "l.processing_history LIKE ? ESCAPE '\\' OR l.hair_origin LIKE ? ESCAPE '\\' OR "
            "l.hair_type LIKE ? ESCAPE '\\' OR l.color LIKE ? ESCAPE '\\')"
        )
        params.extend([pattern] * 6)
    return " AND ".join(where), params


def sort_sql(sort: str) -> str:
    return {
        "recent": "COALESCE(l.published_at, l.created_at) DESC, l.created_at DESC",
        "price-low": "CASE WHEN l.price_cents IS NULL THEN 1 ELSE 0 END, l.price_cents ASC, COALESCE(l.published_at, l.created_at) DESC",
        "price-high": "CASE WHEN l.price_cents IS NULL THEN 1 ELSE 0 END, l.price_cents DESC, COALESCE(l.published_at, l.created_at) DESC",
        "length": "l.length_cm DESC, COALESCE(l.published_at, l.created_at) DESC",
        "weight": "l.weight_grams DESC, COALESCE(l.published_at, l.created_at) DESC",
    }.get(sort, "COALESCE(l.published_at, l.created_at) DESC, l.created_at DESC")


def filter_options(conn, request: Request) -> dict[str, list[tuple[str, str]]]:
    base = options_for(request)
    supported = set(db.approved_origins(conn)) | {"iranian"}
    origins = [(slug, label) for slug, label in base["origin"] if slug in supported]
    if not any(slug == "iranian" for slug, _ in origins):
        origins.insert(0, ("iranian", "Iranian"))
    return {"hair_type": base["hair_type"], "origin": origins, "color": base["color"]}


def save_photos(conn, listing_id: str, prepared: list[dict[str, Any]], title: str, start_position: int = 0) -> None:
    saved: list[str] = []
    try:
        for offset, item in enumerate(prepared):
            filename = assets.save_upload(item["data"], item["extension"])
            saved.append(filename)
            conn.execute(
                """INSERT INTO listing_photos
                   (id, listing_id, filename, original_name, alt_text, content_type, position, provenance, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    security.new_id("photo-"),
                    listing_id,
                    filename,
                    item["original_name"],
                    f"Seller-submitted photograph {start_position + offset + 1} for {title}",
                    item["content_type"],
                    start_position + offset,
                    "Seller-submitted photograph",
                    db.utc_now(),
                ),
            )
    except Exception:
        for filename in saved:
            assets.delete_upload(filename)
        raise


def remove_photos(conn, listing_id: str, form) -> list[str]:
    ids = [item for item in form.getlist("remove_photo") if re.match(r"^photo-[a-f0-9]{24}$", item)]
    filenames: list[str] = []
    for photo_id in ids:
        row = conn.execute(
            "SELECT filename FROM listing_photos WHERE id = ? AND listing_id = ?",
            (photo_id, listing_id),
        ).fetchone()
        if row:
            filenames.append(row["filename"])
            conn.execute("DELETE FROM listing_photos WHERE id = ? AND listing_id = ?", (photo_id, listing_id))
    return filenames


def photo_count(conn, listing_id: str) -> int:
    return conn.execute("SELECT COUNT(*) AS n FROM listing_photos WHERE listing_id = ?", (listing_id,)).fetchone()["n"]


def derive_title(data: Mapping[str, Any], request: Request) -> str:
    labels = labels_for(request)
    return " ".join(
        [
            views.cat_label(labels, "origin", data["hair_origin"]),
            views.cat_label(labels, "hair_type", data["hair_type"]),
            f"{data['length_cm']} cm",
            views.cat_label(labels, "color", data["color"]),
        ]
    )[:110]


LISTING_UPDATE_SQL = """
UPDATE listings SET
 title = ?, seller_name = ?, seller_email = ?, seller_whatsapp = ?, seller_country = ?,
 seller_type = ?, hair_origin = ?, hair_type = ?, length_cm = ?, color = ?, weight_grams = ?,
 hair_condition = ?, processing_history = ?, price_type = ?, price_cents = ?, currency = ?,
 description = ?, status = ?, review_note = ?, reviewed_at = ?, published_at = ?,
 verification_status = ?, verification_evidence = ?, contact_email_consent = ?,
 contact_whatsapp_consent = ?, inquiry_consent = ?, accuracy_consent = ?, updated_at = ?
WHERE id = ?
"""


def update_listing_row(
    conn,
    listing_id: str,
    data: Mapping[str, Any],
    *,
    status: str,
    reviewed_at: str | None,
    published_at: str | None,
    review_note: str = "",
    verification_status: str | None = None,
    verification_evidence: str | None = None,
    reset_verification: bool = False,
) -> None:
    current = db.listing(conn, listing_id, approved_only=False)
    if not current:
        raise HTTPError(404, "Listing not found")
    if reset_verification:
        verification_status = "not_verified"
        verification_evidence = ""
    else:
        verification_status = verification_status or views.rget(current, "verification_status", "not_verified")
        verification_evidence = verification_evidence if verification_evidence is not None else views.rget(current, "verification_evidence")
    conn.execute(
        LISTING_UPDATE_SQL,
        (
            data["title"], data["seller_name"], data["seller_email"], data["seller_whatsapp"],
            data["seller_country"], data["seller_type"], data["hair_origin"], data["hair_type"],
            data["length_cm"], data["color"], data["weight_grams"], data["hair_condition"],
            data["processing_history"], data["price_type"], data["price_cents"], data["currency"],
            data["description"], status, review_note, reviewed_at, published_at,
            verification_status, verification_evidence, data["contact_email_consent"],
            data["contact_whatsapp_consent"], data["inquiry_consent"], data["accuracy_consent"],
            db.utc_now(), listing_id,
        ),
    )


def notify_seller(seller_email: str, buyer: Mapping[str, Any], title: str) -> None:
    """Optional SMTP notification; the inquiry is always stored whether mail works or not."""
    if not (config.SMTP_HOST and config.SMTP_FROM and seller_email and buyer.get("buyer_consent")):
        return
    message = EmailMessage()
    message["Subject"] = security.one_line(f"SHIVA buyer introduction: {title}", 120)
    message["From"] = config.SMTP_FROM
    message["To"] = seller_email
    message["Reply-To"] = buyer["sender_email"]
    message.set_content(
        "A buyer submitted an introduction through SHIVA. It is also available in your private seller management area.\n\n"
        f"Listing: {title}\nBuyer: {buyer['sender_name']}\nReply email: {buyer['sender_email']}\n\n"
        f"Message:\n{buyer['message']}\n\n"
        "SHIVA does not participate in negotiations, payments, shipping, or transaction guarantees."
    )
    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=6) as smtp:
            if config.SMTP_STARTTLS:
                smtp.starttls(context=ssl.create_default_context())
            if config.SMTP_USER and config.SMTP_PASSWORD:
                smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
            smtp.send_message(message)
    except Exception:
        logger.warning("Optional seller notification could not be delivered; inquiry remains stored")


@app.get("/health")
def health(request: Request) -> Response:
    return Response({"status": "ok", "service": "shiva-marketplace"})


@app.get("/")
def home(request: Request) -> Response:
    with db.get_db() as conn:
        featured = list(
            conn.execute(
                """SELECT l.*, (SELECT p.filename FROM listing_photos p
                    WHERE p.listing_id = l.id ORDER BY p.position LIMIT 1) AS main_photo
                   FROM listings l WHERE l.status = 'approved'
                   ORDER BY COALESCE(l.published_at, l.created_at) DESC LIMIT 3"""
            ).fetchall()
        )
        counts = {
            row["hair_type"]: row["n"]
            for row in conn.execute(
                "SELECT hair_type, COUNT(*) AS n FROM listings WHERE status = 'approved' GROUP BY hair_type"
            ).fetchall()
        }
    category_cards = [(slug, label, counts.get(slug, 0)) for slug, label in options_for(request)["hair_type"][:5]]
    return html_response(pages.home(request, featured, labels_for(request), category_cards))


@app.get("/marketplace")
def marketplace(request: Request) -> Response:
    with db.get_db() as conn:
        filters = parse_filters(request, conn)
        where, params = filter_sql(filters)
        result_count = conn.execute(f"SELECT COUNT(*) AS n FROM listings l WHERE {where}", params).fetchone()["n"]
        pages_count = max(1, math.ceil(result_count / PER_PAGE))
        raw_page = security.to_int(request.query("page", "1"), 1, 10_000) or 1
        page_number = min(raw_page, pages_count)
        offset = (page_number - 1) * PER_PAGE
        rows = list(
            conn.execute(
                f"""SELECT l.*, (SELECT p.filename FROM listing_photos p
                      WHERE p.listing_id = l.id ORDER BY p.position LIMIT 1) AS main_photo
                    FROM listings l WHERE {where} ORDER BY {sort_sql(filters['sort'])} LIMIT ? OFFSET ?""",
                [*params, PER_PAGE, offset],
            ).fetchall()
        )
        options = filter_options(conn, request)
    return html_response(
        pages.marketplace(request, filters, options, rows, labels_for(request), result_count, page_number, pages_count)
    )


@app.get("/sell-hair")
def sell_hair_get(request: Request) -> Response:
    return html_response(pages.sell_hair(request, {}, {}, options_for(request)))


@app.post("/sell-hair")
def sell_hair_post(request: Request) -> Response:
    reason = public_guard(request, "sell", limit=6, window=900)
    if reason:
        return guard_redirect("/sell-hair", reason)
    values = pages.form_values_from_request(request.form)
    with db.get_db() as conn:
        data, errors, prepared = forms.parse_listing_form(request.form, conn)
    if errors:
        return html_response(pages.sell_hair(request, values, errors, options_for(request)), 400)
    if not values.get("title", "").strip():
        data["title"] = derive_title(data, request)
    listing_id = security.new_id("listing-")
    manage_token = security.random_token(32)
    now = db.utc_now()
    with db.get_db() as conn:
        conn.execute(
            """INSERT INTO listings
            (id, title, seller_name, seller_email, seller_whatsapp, seller_country, seller_type,
             hair_origin, hair_type, length_cm, color, weight_grams, hair_condition,
             processing_history, price_type, price_cents, currency, description, status,
             contact_email_consent, contact_whatsapp_consent, inquiry_consent, accuracy_consent,
             manage_token_hash, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?, ?, ?)""",
            (
                listing_id, data["title"], data["seller_name"], data["seller_email"],
                data["seller_whatsapp"], data["seller_country"], data["seller_type"],
                data["hair_origin"], data["hair_type"], data["length_cm"], data["color"],
                data["weight_grams"], data["hair_condition"], data["processing_history"],
                data["price_type"], data["price_cents"], data["currency"], data["description"],
                data["contact_email_consent"], data["contact_whatsapp_consent"],
                data["inquiry_consent"], data["accuracy_consent"],
                security.token_hash(manage_token), now, now,
            ),
        )
        save_photos(conn, listing_id, prepared, data["title"])
    manage_url = f"{request.base_url}/manage/{manage_token}"
    return html_response(pages.submission_confirmation(request, manage_url, listing_id, data["title"]))


def detail_response(request: Request, listing_id: str, errors=None, values=None, status: int = 200) -> Response:
    with db.get_db() as conn:
        row = db.listing(conn, listing_id, approved_only=True)
        if not row:
            raise HTTPError(404, "Listing not found")
        photo_rows = db.photos(conn, listing_id)
    return html_response(
        pages.listing_detail(request, row, photo_rows, labels_for(request), errors, values),
        status,
    )


@app.get("/listing/{listing_id}")
def listing_detail(request: Request) -> Response:
    return detail_response(request, request.params["listing_id"])


@app.get("/listing/{listing_id}/contact/whatsapp")
def contact_whatsapp(request: Request) -> Response:
    listing_id = request.params["listing_id"]
    with db.get_db() as conn:
        row = db.listing(conn, listing_id, approved_only=True)
        if not row:
            raise HTTPError(404, "Listing not found")
        if not views.rget(row, "contact_whatsapp_consent"):
            return RedirectResponse(f"/listing/{urllib.parse.quote(listing_id)}?error=unavailable")
        number = "".join(ch for ch in views.rget(row, "seller_whatsapp") if ch.isdigit())
        title = views.rget(row, "title", "SHIVA listing")
    if not number:
        return RedirectResponse(f"/listing/{urllib.parse.quote(listing_id)}?error=unavailable")
    text = urllib.parse.quote(f"Hello, I found your listing “{title}” on SHIVA. I would like to discuss it directly.")
    return external_redirect(f"https://wa.me/{number}?text={text}", "https", "wa.me")


@app.get("/listing/{listing_id}/contact/email")
def contact_email(request: Request) -> Response:
    listing_id = request.params["listing_id"]
    with db.get_db() as conn:
        row = db.listing(conn, listing_id, approved_only=True)
        if not row:
            raise HTTPError(404, "Listing not found")
        if not views.rget(row, "contact_email_consent"):
            return RedirectResponse(f"/listing/{urllib.parse.quote(listing_id)}?error=unavailable")
        email = security.one_line(views.rget(row, "seller_email"), 254)
        title = views.rget(row, "title", "SHIVA listing")
    if not security.valid_email(email):
        return RedirectResponse(f"/listing/{urllib.parse.quote(listing_id)}?error=unavailable")
    subject = urllib.parse.quote(f"SHIVA listing enquiry: {title}")
    return external_redirect(f"mailto:{urllib.parse.quote(email, safe='@')}?subject={subject}", "mailto")


@app.post("/listing/{listing_id}/inquiry")
def listing_inquiry(request: Request) -> Response:
    listing_id = request.params["listing_id"]
    reason = public_guard(request, "listing-inquiry", limit=8, window=600)
    if reason:
        return guard_redirect(f"/listing/{urllib.parse.quote(listing_id)}", reason)
    values = pages.form_values_from_request(request.form)
    data, errors = forms.parse_listing_inquiry(request.form)
    with db.get_db() as conn:
        row = db.listing(conn, listing_id, approved_only=True)
        if not row:
            raise HTTPError(404, "Listing not found")
        if not views.rget(row, "inquiry_consent"):
            return RedirectResponse(f"/listing/{urllib.parse.quote(listing_id)}?error=unavailable")
        if errors:
            return detail_response(request, listing_id, errors, values, 400)
        conn.execute(
            """INSERT INTO inquiries
               (id, listing_id, kind, sender_name, sender_email, subject, message, buyer_consent, status, created_at, ip_hash)
               VALUES (?, ?, 'listing', ?, ?, ?, ?, ?, 'new', ?, ?)""",
            (
                security.new_id("inq-"), listing_id, data["sender_name"], data["sender_email"],
                data["subject"], data["message"], data["buyer_consent"], db.utc_now(), ip_hash(request),
            ),
        )
        seller_email = views.rget(row, "seller_email")
        title = views.rget(row, "title", "SHIVA listing")
    notify_seller(seller_email, data, title)
    return RedirectResponse(f"/listing/{urllib.parse.quote(listing_id)}?notice=inquiry-sent#contact-seller")


@app.get("/report/{listing_id}")
def report_get(request: Request) -> Response:
    listing_id = request.params["listing_id"]
    with db.get_db() as conn:
        row = db.listing(conn, listing_id, approved_only=True)
        if not row:
            raise HTTPError(404, "Listing not found")
    return html_response(pages.report_listing(request, row, {}, {}))


@app.post("/report/{listing_id}")
def report_post(request: Request) -> Response:
    listing_id = request.params["listing_id"]
    reason = public_guard(request, "report", limit=8, window=600)
    if reason:
        return guard_redirect(f"/report/{urllib.parse.quote(listing_id)}", reason)
    values = pages.form_values_from_request(request.form)
    data, errors = forms.parse_report_form(request.form)
    with db.get_db() as conn:
        row = db.listing(conn, listing_id, approved_only=True)
        if not row:
            raise HTTPError(404, "Listing not found")
        if errors:
            return html_response(pages.report_listing(request, row, values, errors), 400)
        conn.execute(
            """INSERT INTO reports(id, listing_id, reason, details, reporter_email, status, created_at, ip_hash)
               VALUES (?, ?, ?, ?, ?, 'new', ?, ?)""",
            (
                security.new_id("report-"), listing_id, data["reason"], data["details"],
                data["reporter_email"], db.utc_now(), ip_hash(request),
            ),
        )
    return RedirectResponse(f"/listing/{urllib.parse.quote(listing_id)}?notice=report-sent")


@app.get("/buyers")
def buyers(request: Request) -> Response:
    return html_response(pages.buyers(request))


@app.get("/about")
def about(request: Request) -> Response:
    return html_response(pages.about(request))


@app.get("/contact")
def contact_get(request: Request) -> Response:
    return html_response(pages.contact(request, request.state.get("settings", {}), {}, {}))


@app.post("/contact")
def contact_post(request: Request) -> Response:
    reason = public_guard(request, "contact", limit=8, window=600)
    if reason:
        return guard_redirect("/contact", reason)
    values = pages.form_values_from_request(request.form)
    data, errors = forms.parse_contact_form(request.form)
    if errors:
        return html_response(pages.contact(request, request.state.get("settings", {}), values, errors), 400)
    with db.get_db() as conn:
        conn.execute(
            """INSERT INTO inquiries
               (id, listing_id, kind, sender_name, sender_email, subject, message, buyer_consent, status, created_at, ip_hash)
               VALUES (?, NULL, ?, ?, ?, ?, ?, ?, 'new', ?, ?)""",
            (
                security.new_id("inq-"), data["inquiry_type"], data["sender_name"],
                data["sender_email"], data["subject"], data["message"], data["buyer_consent"],
                db.utc_now(), ip_hash(request),
            ),
        )
    return RedirectResponse("/contact?notice=contact-sent")


def manage_response(request: Request, token: str, errors=None, values=None, status: int = 200) -> Response:
    with db.get_db() as conn:
        row = db.listing_by_manage_hash(conn, security.token_hash(token))
        if not row:
            raise HTTPError(404, "Management link not found")
        photo_rows = db.photos(conn, views.rget(row, "id"))
        inquiries = list(
            conn.execute(
                "SELECT * FROM inquiries WHERE listing_id = ? ORDER BY created_at DESC",
                (views.rget(row, "id"),),
            ).fetchall()
        )
    if values is None:
        values = pages.row_to_form_values(row)
    manage_url = f"{request.base_url}/manage/{token}"
    return html_response(
        pages.manage_listing(request, row, values, options_for(request), photo_rows, inquiries, manage_url, errors),
        status,
    )


@app.get("/manage/{token}")
def manage_get(request: Request) -> Response:
    return manage_response(request, request.params["token"])


@app.post("/manage/{token}")
def manage_update(request: Request) -> Response:
    token = request.params["token"]
    reason = public_guard(request, "manage-update", limit=10, window=600)
    if reason:
        return guard_redirect(f"/manage/{urllib.parse.quote(token)}", reason)
    values = pages.form_values_from_request(request.form)
    with db.get_db() as conn:
        row = db.listing_by_manage_hash(conn, security.token_hash(token))
        if not row:
            raise HTTPError(404, "Management link not found")
        listing_id = views.rget(row, "id")
        data, errors, prepared = forms.parse_listing_form(request.form, conn)
        removed_files = remove_photos(conn, listing_id, request.form)
        if photo_count(conn, listing_id) + len(prepared) > config.MAX_PHOTOS_PER_LISTING:
            errors["photos"] = f"You may keep up to {config.MAX_PHOTOS_PER_LISTING} photographs."
        if errors:
            conn.rollback()
            for filename in removed_files:
                # The transaction is rolled back; restore no file deletion.
                pass
            return manage_response(request, token, errors, values, 400)
        if not values.get("title", "").strip():
            data["title"] = derive_title(data, request)
        update_listing_row(
            conn, listing_id, data,
            status="pending", reviewed_at=None, published_at=None,
            review_note="", reset_verification=True,
        )
        save_photos(conn, listing_id, prepared, data["title"], photo_count(conn, listing_id))
    for filename in removed_files:
        assets.delete_upload(filename)
    return RedirectResponse(f"/manage/{urllib.parse.quote(token)}?notice=listing-updated")


@app.post("/manage/{token}/withdraw")
def manage_withdraw(request: Request) -> Response:
    token = request.params["token"]
    reason = public_guard(request, "manage-withdraw", limit=8, window=600)
    if reason:
        return guard_redirect(f"/manage/{urllib.parse.quote(token)}", reason)
    with db.get_db() as conn:
        row = db.listing_by_manage_hash(conn, security.token_hash(token))
        if not row:
            raise HTTPError(404, "Management link not found")
        conn.execute(
            "UPDATE listings SET status = 'removed', published_at = NULL, updated_at = ? WHERE id = ?",
            (db.utc_now(), views.rget(row, "id")),
        )
    return RedirectResponse(f"/manage/{urllib.parse.quote(token)}?notice=listing-withdrawn")


@app.post("/manage/{token}/inquiry/{inquiry_id}")
def manage_inquiry_status(request: Request) -> Response:
    token = request.params["token"]
    reason = public_guard(request, "manage-inquiry", limit=20, window=600)
    if reason:
        return guard_redirect(f"/manage/{urllib.parse.quote(token)}", reason)
    status = request.form.get("status")
    if status not in {"new", "read", "resolved"}:
        return RedirectResponse(f"/manage/{urllib.parse.quote(token)}?error=validation")
    with db.get_db() as conn:
        row = db.listing_by_manage_hash(conn, security.token_hash(token))
        if not row:
            raise HTTPError(404, "Management link not found")
        conn.execute(
            "UPDATE inquiries SET status = ? WHERE id = ? AND listing_id = ?",
            (status, request.params["inquiry_id"], views.rget(row, "id")),
        )
    return RedirectResponse(f"/manage/{urllib.parse.quote(token)}?notice=saved")


@app.get("/admin/login")
def admin_login_get(request: Request) -> Response:
    if current_admin(request):
        return RedirectResponse("/admin")
    return html_response(admin_pages.login(request, security.admin_auth_enabled()))


@app.post("/admin/login")
def admin_login_post(request: Request) -> Response:
    reason = public_guard(request, "admin-login", limit=5, window=300)
    if reason == "rate":
        return RedirectResponse("/admin/login?error=rate-limit")
    if reason:
        return RedirectResponse("/admin/login?error=validation")
    if not security.admin_auth_enabled():
        return RedirectResponse("/admin/login?notice=login-disabled")
    if not security.verify_admin_password(request.form.get("password")):
        return RedirectResponse("/admin/login?error=invalid-login")
    token = security.random_token(32)
    csrf_secret = security.csrf_token()
    expiry = int(time.time()) + config.SESSION_TTL
    with db.get_db() as conn:
        db.save_admin_session(conn, security.token_hash(token), csrf_secret, expiry)
    response = RedirectResponse("/admin")
    response.set_cookie(SESSION_COOKIE, token, max_age=config.SESSION_TTL, httponly=True, samesite="Lax")
    return response


@app.post("/admin/logout")
def admin_logout(request: Request) -> Response:
    session = current_admin(request)
    if not session:
        return RedirectResponse("/admin/login?notice=login-required")
    if not csrf_valid(request, session):
        return csrf_redirect()
    token = request.cookie(SESSION_COOKIE)
    with db.get_db() as conn:
        db.delete_admin_session(conn, security.token_hash(token))
    response = RedirectResponse("/admin/login")
    response.delete_cookie(SESSION_COOKIE)
    return response


@app.get("/admin")
def admin_overview(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    with db.get_db() as conn:
        stats = db.marketplace_stats(conn)
        recent_listings = list(conn.execute("SELECT * FROM listings ORDER BY created_at DESC LIMIT 6").fetchall())
        recent_inquiries = list(conn.execute("SELECT * FROM inquiries ORDER BY created_at DESC LIMIT 6").fetchall())
    return html_response(admin_pages.overview(request, session, stats, recent_listings, recent_inquiries))


@app.get("/admin/listings")
def admin_listings(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    status = request.query("status")
    if status not in {"pending", "approved", "rejected", "removed"}:
        status = "all"
    with db.get_db() as conn:
        if status == "all":
            rows = list(conn.execute("SELECT * FROM listings ORDER BY created_at DESC LIMIT 200").fetchall())
        else:
            rows = list(conn.execute("SELECT * FROM listings WHERE status = ? ORDER BY created_at DESC LIMIT 200", (status,)).fetchall())
    return html_response(admin_pages.listings(request, session, rows, labels_for(request), status))


@app.get("/admin/listings/{listing_id}")
def admin_listing_edit_get(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    listing_id = request.params["listing_id"]
    with db.get_db() as conn:
        row = db.listing(conn, listing_id, approved_only=False)
        if not row:
            raise HTTPError(404, "Listing not found")
        photo_rows = db.photos(conn, listing_id)
        reports = list(conn.execute("SELECT id FROM reports WHERE listing_id = ?", (listing_id,)).fetchall())
    return html_response(
        admin_pages.listing_edit(request, session, row, pages.row_to_form_values(row), {}, options_for(request), photo_rows, reports)
    )


@app.post("/admin/listings/{listing_id}")
def admin_listing_edit_post(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    if not csrf_valid(request, session):
        return csrf_redirect()
    listing_id = request.params["listing_id"]
    values = pages.form_values_from_request(request.form)
    with db.get_db() as conn:
        row = db.listing(conn, listing_id, approved_only=False)
        if not row:
            raise HTTPError(404, "Listing not found")
        data, errors, prepared = forms.parse_listing_form(request.form, conn)
        status = request.form.get("status")
        if status not in {"pending", "approved", "rejected", "removed"}:
            errors["status"] = "Choose a valid publication status."
        verification_status = request.form.get("verification_status")
        if verification_status not in dict(forms.VERIFICATION_STATUSES):
            errors["verification_status"] = "Choose a valid verification status."
        verification_evidence = security.clean_text(request.form.get("verification_evidence"), 1000)
        if verification_status == "verified" and len(verification_evidence) < 10:
            errors["verification_evidence"] = "A public evidence summary is required before showing independent verification."
        review_note = security.clean_text(request.form.get("review_note"), 1000)
        removed_files = remove_photos(conn, listing_id, request.form)
        if photo_count(conn, listing_id) + len(prepared) > config.MAX_PHOTOS_PER_LISTING:
            errors["photos"] = f"You may keep up to {config.MAX_PHOTOS_PER_LISTING} photographs."
        if errors:
            conn.rollback()
            photo_rows = db.photos(conn, listing_id)
            reports = list(conn.execute("SELECT id FROM reports WHERE listing_id = ?", (listing_id,)).fetchall())
            return html_response(
                admin_pages.listing_edit(request, session, row, values, errors, options_for(request), photo_rows, reports),
                400,
            )
        now = db.utc_now()
        approved_before = views.rget(row, "status") == "approved"
        published_at = (views.rget(row, "published_at") if approved_before else now) if status == "approved" else None
        reviewed_at = now if status in {"approved", "rejected", "removed"} else None
        update_listing_row(
            conn, listing_id, data,
            status=status, reviewed_at=reviewed_at, published_at=published_at,
            review_note=review_note, verification_status=verification_status,
            verification_evidence=verification_evidence,
        )
        save_photos(conn, listing_id, prepared, data["title"], photo_count(conn, listing_id))
    for filename in removed_files:
        assets.delete_upload(filename)
    return RedirectResponse(f"/admin/listings/{urllib.parse.quote(listing_id)}?notice=saved")


@app.post("/admin/listings/{listing_id}/status")
def admin_listing_status(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    if not csrf_valid(request, session):
        return csrf_redirect()
    listing_id = request.params["listing_id"]
    status = request.form.get("status")
    if status not in {"pending", "approved", "rejected", "removed"}:
        return RedirectResponse("/admin/listings?error=validation")
    review_note = security.clean_text(request.form.get("review_note"), 1000)
    with db.get_db() as conn:
        row = db.listing(conn, listing_id, approved_only=False)
        if not row:
            raise HTTPError(404, "Listing not found")
        now = db.utc_now()
        published_at = (views.rget(row, "published_at") or now) if status == "approved" else None
        conn.execute(
            """UPDATE listings SET status = ?, review_note = ?, reviewed_at = ?, published_at = ?, updated_at = ?
               WHERE id = ?""",
            (status, review_note, now if status != "pending" else None, published_at, now, listing_id),
        )
    return RedirectResponse("/admin/listings?notice=saved")


@app.get("/admin/inquiries")
def admin_inquiries(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    with db.get_db() as conn:
        rows = list(conn.execute("SELECT * FROM inquiries ORDER BY created_at DESC LIMIT 300").fetchall())
    return html_response(admin_pages.inquiries(request, session, rows))


@app.post("/admin/inquiries/{inquiry_id}/status")
def admin_inquiry_status(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    if not csrf_valid(request, session):
        return csrf_redirect()
    status = request.form.get("status")
    if status not in {"new", "read", "resolved", "spam"}:
        return RedirectResponse("/admin/inquiries?error=validation")
    with db.get_db() as conn:
        conn.execute("UPDATE inquiries SET status = ? WHERE id = ?", (status, request.params["inquiry_id"]))
    return RedirectResponse("/admin/inquiries?notice=saved")


@app.get("/admin/reports")
def admin_reports(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    with db.get_db() as conn:
        rows = list(
            conn.execute(
                """SELECT r.*, l.title AS listing_title FROM reports r
                   LEFT JOIN listings l ON l.id = r.listing_id
                   ORDER BY r.created_at DESC LIMIT 300"""
            ).fetchall()
        )
    return html_response(admin_pages.reports(request, session, rows))


@app.post("/admin/reports/{report_id}/status")
def admin_report_status(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    if not csrf_valid(request, session):
        return csrf_redirect()
    status = request.form.get("status")
    if status not in {"new", "reviewed", "resolved", "dismissed"}:
        return RedirectResponse("/admin/reports?error=validation")
    with db.get_db() as conn:
        conn.execute("UPDATE reports SET status = ? WHERE id = ?", (status, request.params["report_id"]))
    return RedirectResponse("/admin/reports?notice=saved")


@app.get("/admin/categories")
def admin_categories(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    with db.get_db() as conn:
        rows = list(conn.execute("SELECT * FROM categories ORDER BY kind, sort_order, label").fetchall())
    return html_response(admin_pages.categories(request, session, rows, {}, {}))


@app.post("/admin/categories/add")
def admin_category_add(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    if not csrf_valid(request, session):
        return csrf_redirect()
    values = pages.form_values_from_request(request.form)
    data, errors = forms.parse_category_form(request.form)
    with db.get_db() as conn:
        exists = conn.execute(
            "SELECT id FROM categories WHERE kind = ? AND slug = ?", (data["kind"], data["slug"])
        ).fetchone()
        if exists:
            errors["label"] = "That category option already exists."
        if errors:
            rows = list(conn.execute("SELECT * FROM categories ORDER BY kind, sort_order, label").fetchall())
            return html_response(admin_pages.categories(request, session, rows, values, errors), 400)
        conn.execute(
            """INSERT INTO categories(id, kind, slug, label, sort_order, active, is_system, created_at)
               VALUES (?, ?, ?, ?, ?, 1, 0, ?)""",
            (security.new_id("category-"), data["kind"], data["slug"], data["label"], data["sort_order"], db.utc_now()),
        )
    return RedirectResponse("/admin/categories?notice=saved")


@app.post("/admin/categories/{category_id}/update")
def admin_category_update(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    if not csrf_valid(request, session):
        return csrf_redirect()
    label = security.one_line(request.form.get("label"), 80)
    order = security.to_int(request.form.get("sort_order", "0"), 0, 9999)
    if len(label) < 2 or order is None:
        return RedirectResponse("/admin/categories?error=validation")
    active = int(request.form.get("active") in {"1", "on", "yes", "true"})
    with db.get_db() as conn:
        conn.execute(
            "UPDATE categories SET label = ?, sort_order = ?, active = ? WHERE id = ?",
            (label, order, active, request.params["category_id"]),
        )
    return RedirectResponse("/admin/categories?notice=saved")


@app.post("/admin/categories/{category_id}/delete")
def admin_category_delete(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    if not csrf_valid(request, session):
        return csrf_redirect()
    with db.get_db() as conn:
        row = conn.execute("SELECT * FROM categories WHERE id = ?", (request.params["category_id"],)).fetchone()
        if not row or row["is_system"]:
            return RedirectResponse("/admin/categories?error=unavailable")
        used = conn.execute(
            "SELECT COUNT(*) AS n FROM listings WHERE hair_type = ? OR hair_origin = ? OR color = ?",
            (row["slug"], row["slug"], row["slug"]),
        ).fetchone()["n"]
        if used:
            return RedirectResponse("/admin/categories?error=unavailable")
        conn.execute("DELETE FROM categories WHERE id = ?", (row["id"],))
    return RedirectResponse("/admin/categories?notice=saved")


@app.get("/admin/settings")
def admin_settings(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    with db.get_db() as conn:
        values = {key: db.get_setting(conn, key) for key in ("public_email", "public_whatsapp", "business_email")}
    return html_response(admin_pages.settings(request, session, values, {}))


@app.post("/admin/settings")
def admin_settings_post(request: Request) -> Response:
    session, redirect = admin_or_redirect(request)
    if redirect:
        return redirect
    if not csrf_valid(request, session):
        return csrf_redirect()
    values = pages.form_values_from_request(request.form)
    data, errors = forms.parse_settings_form(request.form)
    if errors:
        return html_response(admin_pages.settings(request, session, values, errors), 400)
    with db.get_db() as conn:
        for key, value in data.items():
            db.set_setting(conn, key, value)
    return RedirectResponse("/admin/settings?notice=saved")


@app.get("/robots.txt")
def robots(request: Request) -> Response:
    text = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /admin/\n"
        "Disallow: /manage/\n"
        "Disallow: /listing/*/contact/\n"
        f"Sitemap: {request.base_url}/sitemap.xml\n"
    )
    return Response(text, content_type="text/plain; charset=utf-8")


@app.get("/sitemap.xml")
def sitemap(request: Request) -> Response:
    static_paths = [
        "/", "/marketplace", "/sell-hair", "/buyers", "/about", "/contact",
    ]
    with db.get_db() as conn:
        listings = list(
            conn.execute(
                "SELECT id, updated_at, published_at FROM listings WHERE status = 'approved' ORDER BY published_at DESC"
            ).fetchall()
        )
    urls = [(f"{request.base_url}{path}", "") for path in static_paths]
    urls.extend(
        (f"{request.base_url}/listing/{urllib.parse.quote(row['id'])}", views.rget(row, "published_at") or views.rget(row, "updated_at"))
        for row in listings
    )
    entries = []
    for location, lastmod in urls:
        date = str(lastmod)[:10] if lastmod else ""
        entries.append(
            f"<url><loc>{html.escape(location, quote=True)}</loc>"
            f"{f'<lastmod>{html.escape(date)}</lastmod>' if date else ''}</url>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(entries)
        + "</urlset>"
    )
    return Response(xml, content_type="application/xml; charset=utf-8")


db.init_db()

"""Reusable, escaped HTML components and the premium design system shell."""
from __future__ import annotations

import urllib.parse
from typing import Any, Iterable, Mapping

from . import assets, forms, security

e = forms.e

EDITORIAL = {
    "hero": ("/static/editorial/hero-editorial.svg", 1600, 1100),
    "raw": ("/static/editorial/category-raw.svg", 900, 1200),
    "virgin": ("/static/editorial/category-virgin.svg", 900, 1200),
    "remy": ("/static/editorial/category-remy.svg", 900, 1200),
    "bulk": ("/static/editorial/category-bulk.svg", 900, 1200),
    "extensions": ("/static/editorial/category-extensions.svg", 900, 1200),
    "black": ("/static/editorial/tone-natural-black.svg", 1200, 900),
    "brown": ("/static/editorial/tone-brown.svg", 1200, 900),
    "blonde": ("/static/editorial/tone-blonde.svg", 1200, 900),
    "curly": ("/static/editorial/texture-curly.svg", 1200, 900),
    "straight": ("/static/editorial/texture-straight.svg", 1200, 900),
    "wavy": ("/static/editorial/texture-wavy.svg", 1200, 900),
    "texture": ("/static/editorial/texture-closeup.svg", 1600, 900),
    "beauty": ("/static/editorial/editorial-beauty.svg", 1200, 1500),
    "study-long-black": ("/static/editorial/study-long-black.svg", 1200, 900),
    "study-brown": ("/static/editorial/study-brown.svg", 1200, 900),
    "study-blonde": ("/static/editorial/study-blonde.svg", 1200, 900),
    "study-dark-brown": ("/static/editorial/study-dark-brown.svg", 1200, 900),
    "study-curly": ("/static/editorial/study-curly.svg", 1200, 900),
    "study-straight": ("/static/editorial/study-straight.svg", 1200, 900),
    "study-wavy": ("/static/editorial/study-wavy.svg", 1200, 900),
    "study-texture": ("/static/editorial/study-texture.svg", 1200, 900),
    "study-extensions": ("/static/editorial/study-extensions.svg", 1200, 900),
    "study-editorial": ("/static/editorial/study-editorial.svg", 1200, 900),
}

NOTICES = {
    "contact-sent": ("Your enquiry has been recorded securely. SHIVA will review it; no private seller information has been displayed.", "success"),
    "inquiry-sent": ("Your introduction has been recorded for the seller. SHIVA does not negotiate, process payments, or guarantee transactions.", "success"),
    "report-sent": ("Thank you. Your report has been sent for moderation review.", "success"),
    "listing-updated": ("Your listing has been updated and returned to review before publication.", "success"),
    "listing-withdrawn": ("Your listing has been withdrawn from the marketplace.", "success"),
    "saved": ("Changes saved.", "success"),
    "login-required": ("Sign in to continue to the private administration area.", "neutral"),
    "login-disabled": ("Administrator access is disabled until ADMIN_PASSWORD_HASH or ADMIN_PASSWORD is configured.", "error"),
    "invalid-login": ("The administrator password was not accepted.", "error"),
    "session-expired": ("Your administrator session expired. Sign in again.", "neutral"),
    "csrf": ("The security token was invalid. Please try the action again.", "error"),
    "rate-limit": ("Too many submissions from this connection. Please wait before trying again.", "error"),
    "validation": ("Please review the highlighted fields and try again.", "error"),
    "not-found": ("The requested page or listing is not available.", "neutral"),
    "unavailable": ("That action is not available.", "error"),
}


def rget(row: Any, key: str, default: Any = "") -> Any:
    try:
        if key in row.keys():
            value = row[key]
            return default if value is None else value
    except (AttributeError, KeyError, IndexError, TypeError):
        pass
    return default


def cat_label(labels: Mapping[str, Mapping[str, str]], kind: str, slug: str) -> str:
    return labels.get(kind, {}).get(slug, slug.replace("-", " ").replace("_", " ").title())


def condition_short(slug: str) -> str:
    return forms.choices(forms.CONDITIONS, slug).split(" (")[0]


def notice_html(request) -> str:
    code = request.query("notice")
    error_code = request.query("error")
    parts = []
    for key, tone in ((code, None), (error_code, "error")):
        if not key or key not in NOTICES:
            continue
        message, default_tone = NOTICES[key]
        parts.append(
            f'<div class="notice notice--{tone or default_tone}" role="status">'
            f'<span class="notice__label">Notice</span><p>{e(message)}</p></div>'
        )
    return "".join(parts)


def nav_link(href: str, label: str, active: str, key: str) -> str:
    current = ' aria-current="page"' if active == key else ""
    return f'<a class="nav-link{"" if active != key else " is-active"}" href="{href}"{current}>{e(label)}</a>'


def layout(
    request,
    *,
    title: str,
    description: str,
    body: str,
    active: str = "",
    canonical_path: str | None = None,
    page_class: str = "",
    noindex: bool = False,
    og_type: str = "website",
) -> str:
    canonical_path = canonical_path or request.path
    canonical = f"{request.base_url}{canonical_path}"
    page_title = "SHIVA HAIR COMPANY" if title == "Home" else f"{title} — SHIVA HAIR COMPANY"
    settings = request.state.get("settings", {})
    public_email = settings.get("public_email", "")
    public_whatsapp = settings.get("public_whatsapp", "")
    contact_line = ""
    if public_email:
        contact_line += f'<a href="mailto:{e(public_email)}">{e(public_email)}</a>'
    if public_email and public_whatsapp:
        contact_line += '<span aria-hidden="true"> · </span>'
    if public_whatsapp:
        digits = "".join(ch for ch in public_whatsapp if ch.isdigit())
        contact_line += f'<a href="https://wa.me/{e(digits)}">WhatsApp</a>'
    robots = "noindex, nofollow" if noindex else "index, follow, max-image-preview:large"
    nav = "".join(
        [
            nav_link("/", "Home", active, "home"),
            nav_link("/marketplace", "Marketplace", active, "marketplace"),
            nav_link("/buyers", "For Buyers", active, "buyers"),
            nav_link("/about", "About", active, "about"),
            nav_link("/contact", "Contact", active, "contact"),
        ]
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#111111">
<title>{e(page_title)}</title>
<meta name="description" content="{e(description)}">
<meta name="keywords" content="Iranian Human Hair, Iranian Raw Hair, Iranian Virgin Hair, Iranian Hair Wholesale, Human Hair Bulk Supplier, Buy Iranian Hair, Natural Iranian Hair, Human Hair Marketplace, Wholesale Hair Extensions">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:site_name" content="SHIVA HAIR COMPANY">
<meta property="og:type" content="{e(og_type)}">
<meta property="og:title" content="{e(page_title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:image" content="{e(request.base_url)}/static/editorial/hero-editorial.svg">
<meta property="og:image:alt" content="Original abstract editorial artwork with flowing dark hair-like lines.">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(page_title)}">
<meta name="twitter:description" content="{e(description)}">
<meta name="twitter:image" content="{e(request.base_url)}/static/editorial/hero-editorial.svg">
<link rel="icon" href="/static/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/static/css/site.css">
<script src="/static/js/site.js" defer></script>
</head>
<body class="page {e(page_class)}" itemscope itemtype="https://schema.org/WebSite">
<a class="skip-link" href="#main">Skip to main content</a>
<header class="site-header" data-site-header>
  <div class="header-inner">
    <div class="brand" itemscope itemtype="https://schema.org/Organization">
      <meta itemprop="name" content="SHIVA HAIR COMPANY">
      <meta itemprop="foundingDate" content="2014">
      <meta itemprop="url" content="{e(request.base_url)}/">
      <meta itemprop="description" content="An international connection platform for natural Iranian human hair sellers and buyers.">
      <a class="wordmark" href="/" aria-label="SHIVA HAIR COMPANY home">SHIVA</a>
      <span class="brand-detail">SHIVA HAIR COMPANY <span aria-hidden="true">·</span> EST. 2014</span>
    </div>
    <button class="nav-toggle" type="button" data-nav-toggle aria-controls="primary-nav" aria-expanded="false"><span>Menu</span></button>
    <nav class="primary-nav" id="primary-nav" aria-label="Primary navigation" data-primary-nav>{nav}</nav>
    <a class="header-cta" href="/sell-hair">List Your Hair</a>
  </div>
</header>
{notice_html(request)}
<main id="main" tabindex="-1">
{body}
</main>
<footer class="site-footer">
  <div class="footer-grid">
    <div class="footer-brand">
      <div class="wordmark wordmark--footer">SHIVA</div>
      <p class="footer-caption">SHIVA HAIR COMPANY<br>Established 2014</p>
    </div>
    <div class="footer-links">
      <span class="footer-heading">Marketplace</span>
      <a href="/marketplace">Explore listings</a>
      <a href="/sell-hair">List your hair</a>
      <a href="/buyers">For buyers</a>
    </div>
    <div class="footer-links">
      <span class="footer-heading">Company</span>
      <a href="/about">About SHIVA</a>
      <a href="/contact">Contact</a>
      <a href="/admin/login">Administration</a>
    </div>
    <div class="footer-contact">
      <span class="footer-heading">Configured contact</span>
      {f'<p>{contact_line}</p>' if contact_line else '<p>Not configured</p>'}
      <p class="footer-small">Contact details are operator-supplied.</p>
    </div>
  </div>
  <div class="footer-bottom">
    <p>SHIVA is a connection platform. Buyers and sellers communicate directly. SHIVA does not process payments, hold funds, manage shipments, or guarantee transactions.</p>
    <p>© SHIVA HAIR COMPANY · English</p>
  </div>
</footer>
</body>
</html>"""


def editorial_img(
    key: str,
    alt: str,
    *,
    class_name: str = "editorial-image",
    loading: str = "lazy",
    caption: str | None = None,
    figure_class: str = "editorial-figure",
) -> str:
    src, width, height = EDITORIAL[key]
    image = (
        f'<img class="{e(class_name)}" src="{src}" alt="{e(alt)}" '
        f'width="{width}" height="{height}" loading="{loading}" decoding="async">'
    )
    if caption is None:
        return image
    return f'<figure class="{e(figure_class)}">{image}<figcaption class="editorial-caption">{e(caption)}</figcaption></figure>'


def section_heading(eyebrow: str, title: str, text: str = "", *, align: str = "left") -> str:
    subtitle = f'<p class="section-intro">{e(text)}</p>' if text else ""
    return (
        f'<header class="section-heading section-heading--{e(align)}" data-reveal>'
        f'<span class="eyebrow">{e(eyebrow)}</span><h2>{e(title)}</h2>{subtitle}</header>'
    )


def cta_button(href: str, label: str, *, variant: str = "primary", external: bool = False) -> str:
    attrs = ' rel="noopener noreferrer" target="_blank"' if external else ""
    return f'<a class="button button--{e(variant)}" href="{e(href)}"{attrs}>{e(label)}</a>'


def form_protection() -> str:
    return (
        '<input type="hidden" name="form_token" value="' + e(security.make_form_token()) + '">'
        '<div class="honeypot" aria-hidden="true"><label>Leave this field blank'
        '<input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>'
    )


def csrf_hidden(session) -> str:
    return f'<input type="hidden" name="csrf_token" value="{e(rget(session, "csrf_secret"))}">'


def field_error(errors: Mapping[str, str], name: str, field_id: str | None = None) -> str:
    if name not in errors:
        return ""
    error_id = f"{field_id or name}-error"
    return f'<p class="field-error" id="{e(error_id)}" role="alert">{e(errors[name])}</p>'


def described_by(
    errors: Mapping[str, str],
    name: str,
    help_id: str | None = None,
    field_id: str | None = None,
) -> str:
    ids = []
    if help_id:
        ids.append(help_id)
    if name in errors:
        ids.append(f"{field_id or name}-error")
    return f' aria-describedby="{e(" ".join(ids))}"' if ids else ""


def input_field(
    name: str,
    label: str,
    value: str = "",
    *,
    field_id: str | None = None,
    field_type: str = "text",
    errors: Mapping[str, str] | None = None,
    required: bool = False,
    help_text: str = "",
    placeholder: str = "",
    autocomplete: str = "",
    attributes: str = "",
    span: str = "",
) -> str:
    errors = errors or {}
    fid = field_id or name
    required_attr = " required" if required else ""
    invalid = ' aria-invalid="true"' if name in errors else ""
    help_id = f"{fid}-help" if help_text else None
    help_html = f'<p class="field-help" id="{e(help_id)}">{e(help_text)}</p>' if help_text else ""
    auto = f' autocomplete="{e(autocomplete)}"' if autocomplete else ""
    span_class = f" field--{e(span)}" if span else ""
    return (
        f'<div class="field{span_class}">'
        f'<label for="{e(fid)}">{e(label)}{" <span aria-hidden=\"true\">*</span>" if required else ""}</label>'
        f'<input id="{e(fid)}" name="{e(name)}" type="{e(field_type)}" value="{e(value)}" '
        f'placeholder="{e(placeholder)}"{required_attr}{invalid}{auto}{described_by(errors, name, help_id, fid)} {attributes}>'
        f'{help_html}{field_error(errors, name, fid)}</div>'
    )


def select_field(
    name: str,
    label: str,
    options: Iterable[tuple[str, str]],
    value: str = "",
    *,
    field_id: str | None = None,
    errors: Mapping[str, str] | None = None,
    required: bool = False,
    placeholder: str = "All",
    help_text: str = "",
    attributes: str = "",
    span: str = "",
) -> str:
    errors = errors or {}
    fid = field_id or name
    help_id = f"{fid}-help" if help_text else None
    option_html = [f'<option value="">{e(placeholder)}</option>']
    for option_value, option_label in options:
        option_html.append(
            f'<option value="{e(option_value)}"{forms.selected(value, option_value)}>{e(option_label)}</option>'
        )
    span_class = f" field--{e(span)}" if span else ""
    return (
        f'<div class="field{span_class}"><label for="{e(fid)}">{e(label)}'
        f'{" <span aria-hidden=\"true\">*</span>" if required else ""}</label>'
        f'<select id="{e(fid)}" name="{e(name)}"{" required" if required else ""}'
        f'{" aria-invalid=\"true\"" if name in errors else ""}{described_by(errors, name, help_id, fid)} {attributes}>'
        f'{"".join(option_html)}</select>'
        f'{f"<p class=\"field-help\" id=\"{help_id}\">{e(help_text)}</p>" if help_text else ""}'
        f'{field_error(errors, name, fid)}</div>'
    )


def textarea_field(
    name: str,
    label: str,
    value: str = "",
    *,
    field_id: str | None = None,
    errors: Mapping[str, str] | None = None,
    required: bool = False,
    help_text: str = "",
    rows: int = 5,
    placeholder: str = "",
) -> str:
    errors = errors or {}
    fid = field_id or name
    help_id = f"{fid}-help" if help_text else None
    return (
        '<div class="field field--wide">'
        f'<label for="{e(fid)}">{e(label)}{" <span aria-hidden=\"true\">*</span>" if required else ""}</label>'
        f'<textarea id="{e(fid)}" name="{e(name)}" rows="{rows}" placeholder="{e(placeholder)}"'
        f'{" required" if required else ""}{" aria-invalid=\"true\"" if name in errors else ""}'
        f'{described_by(errors, name, help_id, fid)}>{e(value)}</textarea>'
        f'{f"<p class=\"field-help\" id=\"{help_id}\">{e(help_text)}</p>" if help_text else ""}'
        f'{field_error(errors, name, fid)}</div>'
    )


def checkbox_field(
    name: str,
    label: str,
    checked: bool = False,
    *,
    field_id: str | None = None,
    errors: Mapping[str, str] | None = None,
    required: bool = False,
) -> str:
    errors = errors or {}
    fid = field_id or name
    return (
        '<div class="field field--checkbox field--wide">'
        f'<label class="checkbox-label"><input id="{e(fid)}" type="checkbox" name="{e(name)}" value="1"'
        f'{forms.checked(checked)}{" required" if required else ""}>'
        f'<span>{e(label)}</span></label>{field_error(errors, name, fid)}</div>'
    )


def empty_state(
    title: str,
    message: str,
    *,
    primary_href: str = "/sell-hair",
    primary_label: str = "List Your Hair",
    secondary_href: str = "/buyers",
    secondary_label: str = "Buyer Guide",
) -> str:
    return (
        '<section class="empty-state" data-reveal>'
        '<span class="eyebrow">Marketplace status</span>'
        f'<h3>{e(title)}</h3><p>{e(message)}</p>'
        '<div class="button-row">'
        f'{cta_button(primary_href, primary_label)}'
        f'{cta_button(secondary_href, secondary_label, variant="outline")}'
        '</div><p class="legal-note">No sample listings, photographs, sellers, or testimonials are displayed before real records are approved.</p>'
        '</section>'
    )


def listing_card(row, labels: Mapping[str, Mapping[str, str]]) -> str:
    listing_id = rget(row, "id")
    title = rget(row, "title", "Untitled listing")
    main_photo = rget(row, "main_photo", "")
    if main_photo:
        src = assets.media_url(main_photo)
        alt = f"Seller-submitted photograph for {title}"
        image_class = "listing-card__image"
    else:
        src = assets.placeholder_url()
        alt = f"Placeholder image: no seller photograph supplied for {title}"
        image_class = "listing-card__image listing-card__image--placeholder"
    specs = [
        ("Origin", cat_label(labels, "origin", rget(row, "hair_origin"))),
        ("Hair type", cat_label(labels, "hair_type", rget(row, "hair_type"))),
        ("Length", f'{rget(row, "length_cm", 0)} cm'),
        ("Available", forms.format_weight(rget(row, "weight_grams", 0))),
        ("Colour", cat_label(labels, "color", rget(row, "color"))),
        ("Condition", condition_short(rget(row, "hair_condition"))),
        ("Seller", forms.choices(forms.SELLER_TYPES, rget(row, "seller_type"))),
        ("Listed", forms.format_date(rget(row, "published_at"))),
    ]
    spec_html = "".join(
        f'<div class="spec-item"><dt>{e(label)}</dt><dd>{e(value)}</dd></div>' for label, value in specs
    )
    verified = rget(row, "verification_status") == "verified" and bool(rget(row, "verification_evidence"))
    trust = '<span class="trust-tag trust-tag--verified">Independent evidence on file</span>' if verified else '<span class="trust-tag">Seller-declared</span>'
    return (
        f'<article class="listing-card" data-reveal><a class="listing-card__link" href="/listing/{e(listing_id)}" aria-label="View {e(title)}">'
        f'<div class="listing-card__media"><img class="{image_class}" src="{e(src)}" alt="{e(alt)}" width="900" height="1100" loading="lazy" decoding="async"></div>'
        '<div class="listing-card__body">'
        f'<div class="listing-card__top"><span class="eyebrow">{e(cat_label(labels, "hair_type", rget(row, "hair_type")))}</span>{trust}</div>'
        f'<h3>{e(title)}</h3><p class="listing-card__price">{e(forms.format_price(row))}</p>'
        f'<dl class="spec-grid">{spec_html}</dl>'
        '<span class="text-link">View specifications</span></div></a></article>'
    )


def filter_form(filters: Mapping[str, str], options: Mapping[str, Iterable[tuple[str, str]]], result_count: int, page: int, pages: int) -> str:
    def select(name: str, label: str, opts: Iterable[tuple[str, str]], placeholder: str = "All") -> str:
        opts = list(opts)
        option_html = [f'<option value="">{e(placeholder)}</option>']
        for value, text in opts:
            option_html.append(
                f'<option value="{e(value)}"{forms.selected(filters.get(name, ""), value)}>{e(text)}</option>'
            )
        return (
            f'<div class="filter-field"><label for="filter-{e(name)}">{e(label)}</label>'
            f'<select id="filter-{e(name)}" name="{e(name)}" data-auto-submit>{"".join(option_html)}</select></div>'
        )

    active_count = sum(1 for key in ("q", "hair_type", "origin", "length", "color", "weight", "price_type") if filters.get(key))
    return f"""<form class="filters-form" action="/marketplace" method="get" data-filter-form>
<div class="filters-form__top">
  <div class="filter-field filter-field--search"><label for="filter-q">Search listings</label>
    <input id="filter-q" name="q" type="search" value="{e(filters.get('q', ''))}" placeholder="Title, description, or specification" data-search-input>
  </div>
  {select('sort', 'Sort by', forms.SORT_OPTIONS, 'Recently Added')}
  <button class="button button--dark button--small" type="submit">Apply</button>
  <a class="filter-clear" href="/marketplace">Clear all{'' if not active_count else f' ({active_count})'}</a>
</div>
<div class="filters-panel" id="filters-panel" data-filters-panel>
  <div class="filters-panel__head"><span class="eyebrow">Refine</span><button type="button" class="filter-close" data-filter-close>Close filters</button></div>
  <div class="filters-grid">
    {select('hair_type', 'Hair Type', options.get('hair_type', []))}
    {select('origin', 'Hair Origin', options.get('origin', []))}
    {select('length', 'Length', [(slug, label) for slug, label, _, _ in forms.LENGTH_BUCKETS])}
    {select('color', 'Colour', options.get('color', []))}
    {select('weight', 'Weight', [(slug, label) for slug, label, _, _ in forms.WEIGHT_BUCKETS])}
    <div class="filter-field"><label for="filter-price_type">Price</label>
      <select id="filter-price_type" name="price_type" data-auto-submit><option value="">All</option>
      {''.join(f'<option value="{e(value)}"{forms.selected(filters.get("price_type", ""), value)}>{e(label)}</option>' for value, label in forms.PRICE_TYPES)}
      </select>
    </div>
  </div>
  <div class="filters-panel__foot"><span>{result_count} approved listing{'s' if result_count != 1 else ''}</span><button class="button button--primary button--small" type="submit">Show results</button></div>
</div>
<input type="hidden" name="page" value="1">
</form>
<div class="mobile-filter-bar"><button class="button button--outline" type="button" data-filter-open aria-controls="filters-panel" aria-expanded="false">Refine filters{'' if not active_count else f' · {active_count}'}</button><span>{result_count} results</span></div>"""


def query_string(filters: Mapping[str, str], page: int) -> str:
    values = [(key, value) for key, value in filters.items() if value]
    values.append(("page", str(page)))
    return urllib.parse.urlencode(values)


def pagination(filters: Mapping[str, str], page: int, pages: int) -> str:
    if pages <= 1:
        return ""
    links = []
    if page > 1:
        links.append(f'<a class="page-link" href="/marketplace?{e(query_string(filters, page - 1))}">Previous</a>')
    links.append(f'<span class="page-current" aria-current="page">Page {page} of {pages}</span>')
    if page < pages:
        links.append(f'<a class="page-link" href="/marketplace?{e(query_string(filters, page + 1))}">Next</a>')
    return f'<nav class="pagination" aria-label="Marketplace pagination">{"".join(links)}</nav>'


def photo_gallery(row, photo_rows) -> str:
    title = rget(row, "title", "Listing")
    if not photo_rows:
        return (
            '<figure class="listing-gallery listing-gallery--empty">'
            f'<img src="{assets.placeholder_url()}" alt="Explicit placeholder: no seller photographs supplied for {e(title)}" width="1200" height="900">'
            '<figcaption>No seller photographs supplied</figcaption></figure>'
        )
    first = photo_rows[0]
    main_src = assets.media_url(rget(first, "filename"))
    main_alt = rget(first, "alt_text") or f"Seller-submitted photograph for {title}"
    thumbs = []
    for index, photo in enumerate(photo_rows, 1):
        src = assets.media_url(rget(photo, "filename"))
        alt = rget(photo, "alt_text") or f"Seller-submitted photograph {index} for {title}"
        thumbs.append(
            f'<button class="gallery-thumb{"" if index > 1 else " is-active"}" type="button" data-gallery-thumb data-full="{e(src)}" data-alt="{e(alt)}" aria-label="Show seller photograph {index}">'
            f'<img src="{e(src)}" alt="{e(alt)}" width="180" height="180" loading="lazy"></button>'
        )
    return (
        '<div class="listing-gallery" data-gallery>'
        f'<figure class="listing-gallery__main"><img src="{e(main_src)}" alt="{e(main_alt)}" width="1200" height="1400" data-gallery-main>'
        '<figcaption>Seller-submitted listing photograph</figcaption></figure>'
        f'<div class="gallery-thumbs" aria-label="Listing photographs">{"".join(thumbs)}</div></div>'
    )


def trust_panel(row) -> str:
    reviewed = rget(row, "status") == "approved" and bool(rget(row, "reviewed_at"))
    verified = rget(row, "verification_status") == "verified" and bool(rget(row, "verification_evidence"))
    rows = [
        ("Seller-declared", "All hair characteristics and the asking price on this page are supplied by the seller."),
        (
            "Platform-reviewed" if reviewed else "Platform review",
            "Reviewed for publication completeness and policy. This is not authentication of origin, quality, or ownership."
            if reviewed
            else "This listing is awaiting or has not passed the platform’s publication review.",
        ),
        (
            "Independently verified",
            e(rget(row, "verification_evidence"))
            if verified
            else "No independent verification evidence is on file. No verification badge is displayed.",
        ),
    ]
    items = "".join(
        f'<div class="trust-row"><span class="trust-row__label">{e(label)}</span><p>{text if label == "Independently verified" else e(text)}</p></div>'
        for label, text in rows
    )
    return (
        '<section class="trust-panel" aria-labelledby="trust-heading"><span class="eyebrow">Information standard</span>'
        '<h2 id="trust-heading">Trust and specification layers</h2>'
        f'{items}<p class="legal-note">Marketing grades such as 10A, 12A, or 15A are not treated by SHIVA as universally standardized certifications.</p></section>'
    )


def contact_methods(row, errors: Mapping[str, str] | None = None, values: Mapping[str, str] | None = None) -> str:
    errors = errors or {}
    values = values or {}
    listing_id = rget(row, "id")
    email_allowed = bool(rget(row, "contact_email_consent")) and bool(rget(row, "seller_email"))
    whatsapp_allowed = bool(rget(row, "contact_whatsapp_consent")) and bool(rget(row, "seller_whatsapp"))
    inquiry_allowed = bool(rget(row, "inquiry_consent"))
    channels = []
    if whatsapp_allowed:
        channels.append(
            f'<a class="contact-channel" href="/listing/{e(listing_id)}/contact/whatsapp" rel="nofollow">'
            '<span class="contact-channel__label">WhatsApp</span><span>Open a direct conversation</span></a>'
        )
    if email_allowed:
        channels.append(
            f'<a class="contact-channel" href="/listing/{e(listing_id)}/contact/email" rel="nofollow">'
            '<span class="contact-channel__label">Email</span><span>Open your email application</span></a>'
        )
    if not channels:
        channels.append('<p class="legal-note">The seller has not consented to publish direct email or WhatsApp details.</p>')
    form = ""
    if inquiry_allowed:
        def val(name: str) -> str:
            return str(values.get(name, "") or "")

        def flag(name: str) -> bool:
            return val(name).lower() in {"1", "true", "on", "yes"}

        form = f"""<form class="form form--compact" action="/listing/{e(listing_id)}/inquiry" method="post">
{form_protection()}
<div class="form-grid">
{input_field('name', 'Your name', val('name'), required=True, errors=errors, autocomplete='name')}
{input_field('email', 'Your email', val('email'), field_type='email', required=True, errors=errors, autocomplete='email')}
{textarea_field('message', 'Introduction to the seller', val('message'), required=True, errors=errors, rows=5, help_text='Share your requirements. The seller can view this enquiry privately and reply to your email directly.')}
{checkbox_field('reply_consent', 'I consent to SHIVA sharing my name, email, and message with this seller so they can reply to me directly.', flag('reply_consent'), required=True, errors=errors)}
</div><button class="button button--primary" type="submit">Record introduction</button></form>"""
    open_attr = " open" if errors else ""
    return (
        '<section class="contact-panel" id="contact-seller" aria-labelledby="contact-heading">'
        '<span class="eyebrow">Direct introduction</span><h2 id="contact-heading">Contact Seller</h2>'
        '<p>Buyers and sellers negotiate directly. SHIVA does not process payments, hold funds, manage shipments, inspect goods, or guarantee transactions.</p>'
        f'<div class="contact-channels">{"".join(channels)}</div>'
        f'<details class="contact-details"{open_attr}><summary>Use the contact form</summary>{form}</details>'
        '</section>'
    )


def contact_details_block(settings: Mapping[str, str]) -> str:
    def configured(value: str, kind: str) -> str:
        if not value:
            return '<p class="configured-value configured-value--empty">Not configured</p>'
        if kind == "email":
            return f'<p class="configured-value"><a href="mailto:{e(value)}">{e(value)}</a></p>'
        digits = "".join(ch for ch in value if ch.isdigit())
        return f'<p class="configured-value"><a href="https://wa.me/{e(digits)}" rel="noopener noreferrer" target="_blank">Open WhatsApp</a></p>'

    return (
        '<div class="contact-details-grid">'
        f'<div><span class="eyebrow">Email</span>{configured(settings.get("public_email", ""), "email")}<p>Operator-configured public email.</p></div>'
        f'<div><span class="eyebrow">WhatsApp</span>{configured(settings.get("public_whatsapp", ""), "phone")}<p>Operator-configured public number.</p></div>'
        f'<div><span class="eyebrow">Business enquiries</span>{configured(settings.get("business_email", ""), "email")}<p>No details are invented by the website.</p></div>'
        '</div>'
    )


def admin_layout(request, *, title: str, body: str, session, active: str = "") -> str:
    links = (
        ("overview", "/admin", "Overview"),
        ("listings", "/admin/listings", "Listings"),
        ("inquiries", "/admin/inquiries", "Inquiries"),
        ("reports", "/admin/reports", "Reports"),
        ("categories", "/admin/categories", "Categories"),
        ("settings", "/admin/settings", "Contact settings"),
    )
    nav = "".join(
        f'<a href="{href}" class="admin-nav__link{"" if key != active else " is-active"}"{"" if key != active else " aria-current=\"page\""}>{e(label)}</a>'
        for key, href, label in links
    )
    logout = (
        '<form class="admin-logout" action="/admin/logout" method="post">'
        f'{csrf_hidden(session)}<button type="submit">Sign out</button></form>'
    )
    inner = (
        '<div class="admin-shell"><aside class="admin-sidebar" aria-label="Administration">'
        '<span class="eyebrow">Private area</span><div class="admin-wordmark">SHIVA</div>'
        f'<nav class="admin-nav">{nav}</nav>{logout}'
        '<p class="admin-sidebar__note">Approval is a publication review, not independent authentication.</p></aside>'
        f'<section class="admin-content"><header class="admin-header"><span class="eyebrow">SHIVA HAIR COMPANY</span><h1>{e(title)}</h1></header>{body}</section></div>'
    )
    return layout(
        request,
        title=f"Admin · {title}",
        description="Private SHIVA marketplace administration.",
        body=inner,
        page_class="page--admin",
        noindex=True,
    )


def status_badge(status: str) -> str:
    tone = {"approved": "approved", "pending": "pending", "rejected": "rejected", "removed": "removed"}.get(status, "neutral")
    return f'<span class="status-badge status-badge--{tone}">{e(status.title())}</span>'


def stat_card(label: str, value: int, note: str = "") -> str:
    note_html = f'<p>{e(note)}</p>' if note else ""
    return f'<article class="stat-card"><span>{e(label)}</span><strong>{value}</strong>{note_html}</article>'


def simple_table(headers: Iterable[str], rows: Iterable[str]) -> str:
    head = "".join(f"<th>{e(h)}</th>" for h in headers)
    body = "".join(f"<tr>{row}</tr>" for row in rows)
    return f'<div class="table-wrap"><table class="admin-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'

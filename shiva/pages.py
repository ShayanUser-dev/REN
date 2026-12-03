"""Public, seller, and shared page composition."""
from __future__ import annotations

from decimal import Decimal
import urllib.parse
from typing import Any, Mapping

from . import assets, forms, views as v

e = forms.e


def page(request, *, title: str, description: str, body: str, active: str = "", page_class: str = "", noindex: bool = False) -> str:
    return v.layout(
        request,
        title=title,
        description=description,
        body=body,
        active=active,
        page_class=page_class,
        noindex=noindex,
    )


def home(request, featured, labels, category_cards) -> str:
    hero = f"""<section class="hero" data-reveal>
  <div class="hero__copy">
    <span class="eyebrow">SHIVA HAIR COMPANY <span aria-hidden="true">·</span> EST. 2014</span>
    <h1>Where Natural Iranian Hair Meets the World.</h1>
    <p class="hero__lead">Connecting hair sellers, professional suppliers, and international buyers through a dedicated Iranian human hair marketplace.</p>
    <div class="button-row">{v.cta_button('/marketplace', 'Explore Hair Listings')}{v.cta_button('/sell-hair', 'List Your Hair', variant='outline')}</div>
    <p class="hero__model">A connection platform for direct buyer–seller communication. No checkout, payments, or shipment management.</p>
  </div>
  <div class="hero__visual">{v.editorial_img('hero', 'Original abstract editorial artwork with flowing dark hair-like strands, champagne highlights, and an ivory background.', loading='eager', caption='Original editorial artwork — not a product photograph', figure_class='editorial-figure editorial-figure--hero')}</div>
</section>"""

    if featured:
        featured_html = f'<div class="listing-grid listing-grid--featured">{"".join(v.listing_card(row, labels) for row in featured)}</div>'
    else:
        featured_html = v.empty_state(
            "No published listings yet",
            "SHIVA displays only real, seller-submitted listings after review. Be among the first to publish a transparent specification.",
        )
    section_a = (
        '<section class="section section--marketplace" id="featured">'
        + v.section_heading("Section A — Explore the Marketplace", "Featured listings", "Every published record is seller-submitted and reviewed before it appears here.")
        + featured_html
        + '<div class="section-actions"><a class="text-link" href="/marketplace">Open the full marketplace</a></div></section>'
    )

    why_items = [
        ("Iranian hair sourcing", "A dedicated place to describe Iranian natural hair with clear, comparable specifications."),
        ("International connections", "A single English-language platform for sellers, suppliers, professionals, and international buyers."),
        ("Direct buyer–seller communication", "Parties speak directly; SHIVA does not insert itself into negotiations or transactions."),
        ("Transparent hair specifications", "Length, weight, colour, condition, processing history, quantity, and price status are visible before contact."),
        ("Professional wholesale opportunities", "Bulk quantities and supplier records can be discovered without a retail checkout metaphor."),
    ]
    why_rows = "".join(
        f'<article class="editorial-row" data-reveal><span class="editorial-row__number">{index:02d}</span><h3>{e(title)}</h3><p>{e(text)}</p></article>'
        for index, (title, text) in enumerate(why_items, 1)
    )
    section_b = '<section class="section section--dark"><div class="section-inner">' + v.section_heading("Section B — Why SHIVA", "A marketplace built around clarity", "Designed for professional comparison, direct introductions, and an honest distinction between claims and verification.") + f'<div class="editorial-rows">{why_rows}</div></div></section>'

    image_keys = {"raw": "raw", "virgin": "virgin", "remy": "remy", "bulk": "bulk", "extensions": "extensions"}
    cards = []
    for slug, label, count in category_cards:
        key = image_keys.get(slug, "texture")
        cards.append(
            f'<a class="category-card" href="/marketplace?hair_type={e(slug)}" data-reveal>'
            f'{v.editorial_img(key, f"Original editorial artwork for the {label} category", class_name="category-card__image")}'
            f'<div class="category-card__body"><span class="eyebrow">Hair type</span><h3>{e(label)}</h3>'
            f'<p>{count} approved listing{"s" if count != 1 else ""}</p><span class="text-link">Explore</span></div></a>'
        )
    if not cards:
        cards.append('<p>Categories are being configured.</p>')
    section_c = '<section class="section"><div class="section-inner">' + v.section_heading("Section C — Explore by Hair Type", "A considered view of hair categories", "Visual studies introduce each category; marketplace results always come from real approved records.") + f'<div class="category-grid">{"".join(cards)}</div></div></section>'

    steps = [
        ("Discover or list natural hair", "Browse transparent specifications or submit your own seller-declared record."),
        ("Review hair specifications", "Compare origin, length, weight, condition, processing history, photographs, and price status."),
        ("Connect directly with the other party", "Use consented contact channels and conduct your own discussion and due diligence."),
    ]
    step_cards = "".join(
        f'<article class="step-card" data-reveal><span class="step-card__number">{index:02d}</span><h3>{e(title)}</h3><p>{e(text)}</p></article>'
        for index, (title, text) in enumerate(steps, 1)
    )
    section_d = '<section class="section section--ivory"><div class="section-inner">' + v.section_heading("Section D — How It Works", "Three simple steps") + f'<div class="step-grid">{step_cards}</div></div></section>'

    audiences = [
        "Individual Sellers", "Hair Collectors", "Wholesale Suppliers",
        "Hair Extension Professionals", "Hair Salons", "Manufacturers",
    ]
    audience_html = "".join(f'<li data-reveal><span>{index:02d}</span>{e(item)}</li>' for index, item in enumerate(audiences, 1))
    section_e = '<section class="section"><div class="section-inner split-layout"><div>' + v.section_heading("Section E — Who We Serve", "One platform, distinct professional roles", "SHIVA is built for the full chain of natural hair sourcing without pretending to own the inventory.") + '</div>' + f'<ul class="audience-list">{audience_html}</ul></div></section>'

    section_f = (
        '<section class="section company-section"><div class="company-section__visual">'
        + v.editorial_img('beauty', 'Original premium beauty editorial artwork with sculptural light and warm neutral tones.', caption='Original editorial artwork — not a photograph of SHIVA inventory')
        + '</div><div class="company-section__copy">'
        + v.section_heading("Section F — Company Introduction", "SHIVA HAIR COMPANY", "Established in 2014.")
        + '<p>SHIVA focuses on Iranian natural human hair and international connections between sellers and buyers.</p>'
        + '<p>The company operates a dedicated connection platform. It does not present itself as a payment provider, escrow service, shipper, or guarantor of third-party transactions.</p>'
        + v.cta_button('/about', 'Read the company profile', variant='outline')
        + '</div></section>'
    )

    section_g = (
        '<section class="final-cta"><div class="final-cta__inner" data-reveal><span class="eyebrow">SHIVA HAIR COMPANY</span>'
        '<h2>Your Connection to the World of Iranian Hair.</h2>'
        f'<div class="button-row">{v.cta_button("/marketplace", "Explore Hair Listings", variant="light")}{v.cta_button("/sell-hair", "List Your Hair", variant="outline-light")}</div>'
        '<p>Direct communication. Seller-declared specifications. No checkout.</p></div></section>'
    )
    body = hero + section_a + section_b + section_c + section_d + section_e + section_f + section_g
    return page(
        request,
        title="Home",
        description="SHIVA HAIR COMPANY connects international buyers with sellers of natural Iranian human hair. Explore transparent listings and contact sellers directly.",
        body=body,
        active="home",
        page_class="page--home",
    )


def marketplace(request, filters, options, rows, labels, result_count: int, page_number: int, pages_count: int) -> str:
    cards = "".join(v.listing_card(row, labels) for row in rows)
    results = (
        f'<div class="listing-grid">{cards}</div>' if rows else v.empty_state(
            "No listings match this view",
            "There are no approved seller records for the current filters. Clear the filters or return when sellers have published listings.",
            secondary_href="/sell-hair",
            secondary_label="List Your Hair",
        )
    )
    body = f"""<section class="page-hero page-hero--marketplace">
  <span class="eyebrow">Marketplace</span><h1>Explore natural hair listings.</h1>
  <p>Real seller-submitted records, reviewed before publication. Compare specifications before making a direct introduction.</p>
</section>
<section class="marketplace-section">
  <div class="marketplace-toolbar">{v.filter_form(filters, options, result_count, page_number, pages_count)}</div>
  <div class="marketplace-results" aria-live="polite">{results}</div>
  {v.pagination(filters, page_number, pages_count)}
  <p class="legal-note marketplace-note">All listing information is seller-declared. Publication review checks completeness and policy, not authenticity. SHIVA does not process payments, hold funds, manage shipping, or guarantee transactions.</p>
</section>"""
    return page(
        request,
        title="Marketplace",
        description="Search and filter real Iranian human hair and international hair listings by type, origin, length, weight, colour, and price. Contact sellers directly.",
        body=body,
        active="marketplace",
        page_class="page--marketplace",
    )


def form_values_from_request(form) -> dict[str, str]:
    return {key: form.get(key) for key in form.values}


def row_to_form_values(row) -> dict[str, str]:
    cents = v.rget(row, "price_cents")
    price = "" if cents is None else f"{Decimal(int(cents)) / Decimal(100):.2f}"
    return {
        "title": v.rget(row, "title"),
        "full_name": v.rget(row, "seller_name"),
        "email": v.rget(row, "seller_email"),
        "whatsapp": v.rget(row, "seller_whatsapp"),
        "country": v.rget(row, "seller_country"),
        "seller_type": v.rget(row, "seller_type"),
        "hair_origin": v.rget(row, "hair_origin"),
        "hair_type": v.rget(row, "hair_type"),
        "length_cm": str(v.rget(row, "length_cm", "")),
        "color": v.rget(row, "color"),
        "weight_grams": str(v.rget(row, "weight_grams", "")),
        "condition": v.rget(row, "hair_condition"),
        "processing_history": v.rget(row, "processing_history"),
        "price_type": v.rget(row, "price_type"),
        "price": price,
        "currency": v.rget(row, "currency", "USD"),
        "description": v.rget(row, "description"),
        "show_email": str(bool(v.rget(row, "contact_email_consent", 0))),
        "show_whatsapp": str(bool(v.rget(row, "contact_whatsapp_consent", 0))),
        "inquiry_consent": str(bool(v.rget(row, "inquiry_consent", 0))),
        "accuracy_consent": str(bool(v.rget(row, "accuracy_consent", 0))),
        "status": v.rget(row, "status", "pending"),
        "review_note": v.rget(row, "review_note"),
        "verification_status": v.rget(row, "verification_status", "not_verified"),
        "verification_evidence": v.rget(row, "verification_evidence"),
    }


def listing_form_html(
    *,
    action: str,
    values: Mapping[str, str],
    errors: Mapping[str, str],
    options: Mapping[str, list[tuple[str, str]]],
    mode: str,
    session=None,
    photo_rows=(),
    verification: bool = False,
) -> str:
    def val(name: str) -> str:
        return str(values.get(name, "") or "")

    def flag(name: str) -> bool:
        return val(name).lower() in {"1", "true", "on", "yes"}

    protection = v.csrf_hidden(session) if mode == "admin" else v.form_protection()
    hidden = '<input type="hidden" name="client_optimized" value="0" data-client-optimized>'
    submit_label = {"create": "Submit Listing for Review", "manage": "Save and Return to Review", "admin": "Save Listing"}[mode]
    existing_photos = ""
    if photo_rows:
        items = []
        for index, photo in enumerate(photo_rows, 1):
            filename = v.rget(photo, "filename")
            items.append(
                f'<label class="photo-edit"><img src="{e(assets.media_url(filename))}" alt="Existing seller-submitted photograph {index}" width="120" height="120" loading="lazy">'
                f'<span><input type="checkbox" name="remove_photo" value="{e(v.rget(photo, "id"))}"> Remove photograph {index}</span></label>'
            )
        existing_photos = f'<fieldset class="existing-photos"><legend>Existing seller photographs</legend><div class="photo-edit-grid">{"".join(items)}</div></fieldset>'

    admin_fields = ""
    if verification:
        admin_fields = f"""<fieldset class="form-section form-section--admin"><legend>Moderation and evidence</legend><div class="form-grid">
{v.select_field('status', 'Publication status', [('pending','Pending'),('approved','Approved'),('rejected','Rejected'),('removed','Removed')], val('status'), errors=errors, required=True, placeholder='Select')}
{v.select_field('verification_status', 'Independent verification', forms.VERIFICATION_STATUSES, val('verification_status'), errors=errors, required=True, placeholder='Select', help_text='Never set to verified without an actual evidence summary.')}
{v.textarea_field('review_note', 'Internal moderation note', val('review_note'), errors=errors, rows=3, help_text='Internal note; not shown as a public trust claim.')}
{v.textarea_field('verification_evidence', 'Public independent-verification evidence summary', val('verification_evidence'), errors=errors, rows=3, help_text='Shown publicly only when verification status is independently verified. Do not include private information.')}
</div></fieldset>"""

    return f"""<div class="form-layout">
<div class="form-main">
<form class="form form--listing" action="{e(action)}" method="post" enctype="multipart/form-data" data-optimize-uploads>
{protection}{hidden}
<fieldset class="form-section"><legend>Listing presentation</legend><div class="form-grid">
{v.input_field('title', 'Listing title', val('title'), errors=errors, help_text='Optional. Use a factual title; do not imply certification.')}
</div></fieldset>
<fieldset class="form-section"><legend>Seller information</legend><div class="form-grid">
{v.input_field('full_name', 'Full Name', val('full_name'), errors=errors, required=True, autocomplete='name')}
{v.input_field('email', 'Email', val('email'), field_type='email', errors=errors, required=True, autocomplete='email', help_text='Private unless you explicitly consent to a public email contact link.')}
{v.input_field('whatsapp', 'WhatsApp Number', val('whatsapp'), errors=errors, required=True, placeholder='Include country code', autocomplete='tel')}
{v.input_field('country', 'Country', val('country'), errors=errors, required=True, autocomplete='country-name')}
{v.select_field('seller_type', 'Seller Type', forms.SELLER_TYPES, val('seller_type'), errors=errors, required=True, placeholder='Select')}
</div></fieldset>
<fieldset class="form-section"><legend>Hair specifications</legend><div class="form-grid">
{v.select_field('hair_origin', 'Hair Origin', options.get('origin', []), val('hair_origin'), errors=errors, required=True, placeholder='Select')}
{v.select_field('hair_type', 'Hair Type', options.get('hair_type', []), val('hair_type'), errors=errors, required=True, placeholder='Select')}
{v.input_field('length_cm', 'Hair Length (cm)', val('length_cm'), field_type='number', errors=errors, required=True, attributes='min="10" max="200" step="1"')}
{v.select_field('color', 'Hair Colour', options.get('color', []), val('color'), errors=errors, required=True, placeholder='Select')}
{v.input_field('weight_grams', 'Available Weight (grams)', val('weight_grams'), field_type='number', errors=errors, required=True, attributes='min="1" max="1000000" step="1"', help_text='Enter grams; the website displays kilograms above 1,000g.')}
{v.select_field('condition', 'Hair Condition', forms.CONDITIONS, val('condition'), errors=errors, required=True, placeholder='Select')}
{v.textarea_field('processing_history', 'Processing History', val('processing_history'), errors=errors, required=True, rows=4, help_text='Describe washing, dyeing, chemical treatment, heat processing, or state that it is unknown. Do not rely on grade labels.')}
{v.textarea_field('description', 'Additional Description', val('description'), errors=errors, required=True, rows=6)}
</div></fieldset>
<fieldset class="form-section"><legend>Commercial terms</legend><div class="form-grid">
{v.select_field('price_type', 'Price Type', forms.PRICE_TYPES, val('price_type'), errors=errors, required=True, placeholder='Select')}
{v.input_field('price', 'Asking Price', val('price'), field_type='number', errors=errors, attributes='min="0" step="0.01" inputmode="decimal"', help_text='Required for Fixed Price; optional indicative amount for Negotiable.')}
{v.select_field('currency', 'Currency', [(code, code) for code in forms.CURRENCIES], val('currency') or 'USD', errors=errors, required=True, placeholder='Select')}
</div><p class="legal-note">SHIVA does not collect or process payments. Price information is an asking price or seller-declared status only.</p></fieldset>
<fieldset class="form-section"><legend>Actual listing photographs</legend>{existing_photos}
{v.input_field('photos', 'Upload photographs', field_type='file', errors=errors, attributes='multiple accept="image/jpeg,image/png,image/webp" data-image-input', help_text=f'Optional. Up to {forms.config_max_photos()} JPEG, PNG, or WebP photographs of your actual hair. Images are resized before upload and metadata is removed.')}
<p class="upload-status" data-upload-status aria-live="polite"></p>
<p class="legal-note">Only upload photographs you own or are authorised to share. Editorial artwork is never substituted for a real listing photograph.</p></fieldset>
<fieldset class="form-section"><legend>Contact permissions and declaration</legend>
{v.checkbox_field('inquiry_consent', 'I consent to SHIVA recording buyer introductions and showing them to me in my private seller management area. My private contact details are not published by this permission.', flag('inquiry_consent'), errors=errors, required=True)}
{v.checkbox_field('show_email', 'I additionally consent to a public email contact link for this listing.', flag('show_email'), errors=errors)}
{v.checkbox_field('show_whatsapp', 'I additionally consent to a public WhatsApp contact link for this listing.', flag('show_whatsapp'), errors=errors)}
{v.checkbox_field('accuracy_consent', 'I declare that the information and photographs are accurate, seller-owned or authorised, and that I understand misleading listings may be removed.', flag('accuracy_consent'), errors=errors, required=True)}
<p class="legal-note">Listings are reviewed before publication. Approval is a completeness and policy review, not independent authentication.</p></fieldset>
{admin_fields}
<div class="form-actions"><button class="button button--primary" type="submit" data-submit-button>{e(submit_label)}</button><a class="text-link" href="/marketplace">Cancel</a></div>
</form>
</div>
<aside class="form-aside" aria-label="Submission guidance">
<span class="eyebrow">Before you submit</span><h2>Specifications build trust.</h2>
<ol><li>Describe the actual hair, not a marketing grade.</li><li>State treatment and processing history clearly.</li><li>Upload only your own photographs.</li><li>Choose which contact channels may be public.</li><li>Expect a review before the listing appears.</li></ol>
<p>SHIVA connects parties; it does not verify every claim, process payments, hold funds, arrange shipping, or guarantee transactions.</p>
</aside></div>"""


def sell_hair(request, values, errors, options) -> str:
    body = f"""<section class="page-hero page-hero--form"><span class="eyebrow">List Your Hair</span><h1>Publish a transparent specification.</h1>
<p>Submit actual hair information for review. Buyers will contact you directly through the channels you permit.</p></section>
{listing_form_html(action='/sell-hair', values=values, errors=errors, options=options, mode='create')}"""
    return page(
        request,
        title="List Your Hair",
        description="Submit a natural human hair listing to SHIVA HAIR COMPANY. Provide transparent specifications, real photographs, and consent for direct buyer contact.",
        body=body,
        active="sell",
        page_class="page--form",
    )


def submission_confirmation(request, manage_url: str, listing_id: str, title: str) -> str:
    body = f"""<section class="confirmation" data-reveal><span class="eyebrow">Submission received</span>
<h1>Your listing is awaiting review.</h1><p><strong>{e(title)}</strong> has been recorded with reference <code>{e(listing_id)}</code>. It will not appear in the marketplace until an administrator approves it.</p>
<div class="confirmation__token"><label for="manage-url">Your private one-time management link</label>
<div class="copy-row"><input id="manage-url" type="text" value="{e(manage_url)}" readonly data-copy-source>
<button class="button button--dark button--small" type="button" data-copy-button>Copy link</button></div>
<p>Save this link now. It is shown once, grants editing access, and should not be shared. SHIVA cannot recover a lost management link.</p></div>
<div class="button-row"><a class="button button--primary" href="/marketplace">Return to Marketplace</a><a class="button button--outline" href="{e(manage_url)}">Open Management</a></div>
<p class="legal-note">No payment has been taken and no transaction has been created. Buyer and seller negotiations remain entirely between the parties.</p></section>"""
    return page(
        request,
        title="Listing Submitted",
        description="Your SHIVA marketplace listing has been received for review.",
        body=body,
        active="sell",
        page_class="page--confirmation",
        noindex=True,
    )


def listing_detail(request, row, photo_rows, labels, errors=None, values=None) -> str:
    errors = errors or {}
    values = values or {}
    listing_id = v.rget(row, "id")
    title = v.rget(row, "title", "Listing")
    specs = [
        ("Hair origin", v.cat_label(labels, "origin", v.rget(row, "hair_origin"))),
        ("Hair type", v.cat_label(labels, "hair_type", v.rget(row, "hair_type"))),
        ("Length", f'{v.rget(row, "length_cm", 0)} cm'),
        ("Available weight", forms.format_weight(v.rget(row, "weight_grams", 0))),
        ("Colour", v.cat_label(labels, "color", v.rget(row, "color"))),
        ("Condition", forms.choices(forms.CONDITIONS, v.rget(row, "hair_condition"))),
        ("Processing history", v.rget(row, "processing_history")),
        ("Price", forms.format_price(row)),
        ("Seller type", forms.choices(forms.SELLER_TYPES, v.rget(row, "seller_type"))),
        ("Seller country", v.rget(row, "seller_country")),
        ("Publication date", forms.format_date(v.rget(row, "published_at"))),
    ]
    spec_rows = "".join(
        f'<div class="detail-spec"><dt>{e(label)}</dt><dd>{forms.nl2br(value)}</dd></div>' for label, value in specs
    )
    body = f"""<section class="listing-detail">
<div class="listing-detail__head"><nav class="breadcrumb" aria-label="Breadcrumb"><a href="/marketplace">Marketplace</a><span aria-hidden="true">/</span><span>Listing</span></nav>
<span class="eyebrow">{e(v.cat_label(labels, 'hair_type', v.rget(row, 'hair_type')))} · {e(v.cat_label(labels, 'origin', v.rget(row, 'hair_origin')))}</span>
<h1>{e(title)}</h1><div class="listing-detail__meta"><p class="detail-price">{e(forms.format_price(row))}</p><p>Published {e(forms.format_date(v.rget(row, 'published_at')))} · Seller-declared information</p></div>
<div class="button-row">{v.cta_button('#contact-seller', 'Contact Seller')}<a class="button button--outline" href="/report/{e(listing_id)}">Report Listing</a></div></div>
<div class="listing-detail__layout"><div class="listing-detail__gallery">{v.photo_gallery(row, photo_rows)}</div>
<div class="listing-detail__specs"><span class="eyebrow">Specification</span><h2>Hair details</h2><dl class="detail-specs">{spec_rows}</dl>
<section class="description-block"><h3>Additional description</h3>{forms.paragraphs(v.rget(row, 'description'))}</section>
<div class="seller-block"><span class="eyebrow">Seller information</span><p>{e(forms.choices(forms.SELLER_TYPES, v.rget(row, 'seller_type')))} · {e(v.rget(row, 'seller_country'))}</p><p class="legal-note">Private contact details are not displayed without channel-specific seller consent.</p></div></div></div>
{v.trust_panel(row)}
{v.contact_methods(row, errors, values)}
<section class="report-note"><span class="eyebrow">Responsible trading</span><p>Buyers and sellers are responsible for their own inspection, negotiation, payment terms, shipment arrangements, and dispute resolution. SHIVA does not process payments, hold customer funds, manage shipments, or guarantee transactions.</p><a class="text-link" href="/report/{e(listing_id)}">Report this listing</a></section>
</section>"""
    return page(
        request,
        title=title,
        description=f"Review seller-declared specifications for {forms.excerpt(title, 100)} on the SHIVA international human hair marketplace and contact the seller directly.",
        body=body,
        active="marketplace",
        page_class="page--listing",
        noindex=False,
    )


def buyers(request) -> str:
    topics = [
        ("Individual hair listings", "Review single-seller records with a clear length, weight, colour, condition, and processing history."),
        ("Wholesale hair sourcing", "Compare seller-declared quantities and price status before beginning a direct professional conversation."),
        ("Professional suppliers", "Identify collector, supplier, salon, extension, and manufacturer seller types without assuming platform endorsement."),
        ("Bulk quantities", "Use available-weight filters to locate records that match a quantity requirement when sellers publish them."),
        ("Direct seller communication", "Use consented WhatsApp, email, or the private inquiry channel; conduct your own due diligence."),
    ]
    topic_cards = "".join(
        f'<article class="value-card" data-reveal><span class="eyebrow">{index:02d}</span><h3>{e(title)}</h3><p>{e(text)}</p></article>'
        for index, (title, text) in enumerate(topics, 1)
    )
    studies = [
        ("study-long-black", "Long natural black hair", "Abstract editorial study of long, deep-black hair strands."),
        ("study-brown", "Natural brown hair", "Abstract editorial study of natural brown hair tones."),
        ("study-blonde", "Blonde human hair", "Abstract editorial study of pale blonde hair tones."),
        ("study-dark-brown", "Dark brown hair", "Abstract editorial study of dark brown hair and low light."),
        ("study-curly", "Curly hair", "Abstract editorial study of curved and coiled hair forms."),
        ("study-straight", "Straight hair", "Abstract editorial study of straight parallel hair lines."),
        ("study-wavy", "Wavy hair", "Abstract editorial study of soft waves and movement."),
        ("study-texture", "Hair texture close-up", "Abstract close-up editorial study of fine hair texture."),
        ("study-extensions", "Professional hair extension photography", "Abstract editorial study inspired by professional extension presentation."),
        ("study-editorial", "Premium beauty editorial photography", "Abstract premium beauty editorial study in warm neutral tones."),
    ]
    gallery = "".join(
        f'<figure class="study-card"><div class="study-card__image">{v.editorial_img(key, alt + " Original editorial artwork, not inventory photography.", class_name="study-card__img")}</div><figcaption><span>{e(title)}</span><small>Original editorial artwork</small></figcaption></figure>'
        for key, title, alt in studies
    )
    body = f"""<section class="page-hero page-hero--buyers"><span class="eyebrow">For International Buyers</span><h1>Find Iranian human hair through clear specifications.</h1>
<p>SHIVA is a connection platform, not a shop. Discover real seller records, assess what has been declared, and communicate directly.</p>
{v.cta_button('/marketplace', 'Explore Listings')}</section>
<section class="section"><div class="section-inner">{v.section_heading('Buyer pathways', 'A professional sourcing process', 'Availability depends on actual seller submissions; no inventory is implied.')}<div class="value-grid">{topic_cards}</div></div></section>
<section class="section section--ivory"><div class="section-inner">{v.section_heading('Visual research', 'Hair studies', 'Ten distinct original editorial studies. These are visual references, not stock photographs and not SHIVA inventory.')}<div class="study-grid">{gallery}</div></div></section>
<section class="buyer-guidance"><div><span class="eyebrow">Before contacting a seller</span><h2>Read the layers, then decide.</h2></div><div><p>All hair characteristics are seller-declared. A publication review is not an authentication of origin or quality. Independent verification is shown only when actual evidence has been recorded.</p><p>SHIVA does not process payments, hold funds, inspect goods, manage shipments, or guarantee transactions. Agree terms directly and perform your own due diligence.</p>{v.cta_button('/marketplace','Explore Listings', variant='light')}</div></section>"""
    return page(
        request,
        title="Buyers",
        description="Learn how international buyers can discover Iranian human hair, wholesale sourcing, bulk quantities, and professional suppliers through direct seller contact on SHIVA.",
        body=body,
        active="buyers",
        page_class="page--buyers",
    )


def about(request) -> str:
    body = f"""<section class="page-hero page-hero--about"><span class="eyebrow">About SHIVA</span><h1>SHIVA HAIR COMPANY</h1><p>Established in 2014. Focused on Iranian natural human hair and international connections.</p></section>
<section class="about-layout"><div class="about-copy"><span class="eyebrow">Company profile</span><h2>An international connection platform.</h2>
<p>SHIVA connects individual hair sellers, professional collectors, wholesale suppliers, hair extension professionals, hair salons, manufacturers, and international buyers.</p>
<p>The platform is dedicated to clear, seller-declared hair specifications and direct buyer–seller communication. It is not a traditional ecommerce store.</p>
<p>SHIVA does not process payments, hold customer funds, manage shipments, or guarantee third-party transactions.</p>
<div class="about-facts"><div><span>Company</span><strong>SHIVA HAIR COMPANY</strong></div><div><span>Established</span><strong>2014</strong></div><div><span>Focus</span><strong>Natural Iranian human hair</strong></div><div><span>Website language</span><strong>English</strong></div></div>
<p class="legal-note">No addresses, production facilities, certifications, partnerships, export statistics, or customer testimonials are claimed on this website.</p></div>
<div class="about-visual">{v.editorial_img('texture', 'Original abstract hair-texture editorial artwork in black, ivory, and champagne tones.', caption='Original editorial artwork — not a company photograph')}</div></section>
<section class="section section--dark"><div class="section-inner"><div class="principles"><div><span class="eyebrow">Platform role</span><h2>Connection, not transaction.</h2></div><div><p>Publication review checks that a submission is complete and suitable for the marketplace. It does not independently authenticate hair, ownership, origin, or condition.</p><p>Independent verification is displayed only with recorded evidence. Buyers and sellers remain responsible for their own negotiations and diligence.</p></div></div></div></section>"""
    return page(
        request,
        title="About",
        description="SHIVA HAIR COMPANY, established in 2014, is an international connection platform focused on Iranian natural human hair and direct buyer-seller communication.",
        body=body,
        active="about",
        page_class="page--about",
    )


def _contact_form_html(
    *,
    kind: str,
    title: str,
    intro: str,
    inquiry_type: str,
    values: Mapping[str, str],
    errors: Mapping[str, str],
    prefix: str,
    subject_default: str = "",
) -> str:
    active_errors = errors if kind == values.get("form_kind", "") else {}
    def val(name: str) -> str:
        return str(values.get(name, "") or "")

    def flag(name: str) -> bool:
        return val(name).lower() in {"1", "true", "on", "yes"}

    return f"""<form class="form form--contact" action="/contact" method="post" id="form-{e(kind)}">
{v.form_protection()}<input type="hidden" name="form_kind" value="{e(kind)}"><input type="hidden" name="inquiry_type" value="{e(inquiry_type)}">
<fieldset class="form-section"><legend>{e(title)}</legend><p class="form-intro">{e(intro)}</p><div class="form-grid">
{v.input_field('name', 'Full Name', val('name'), field_id=f'{prefix}-name', errors=active_errors, required=True, autocomplete='name')}
{v.input_field('email', 'Email', val('email'), field_id=f'{prefix}-email', field_type='email', errors=active_errors, required=True, autocomplete='email')}
{v.input_field('subject', 'Subject', val('subject') or subject_default, field_id=f'{prefix}-subject', errors=active_errors)}
{v.textarea_field('message', 'Message', val('message'), field_id=f'{prefix}-message', errors=active_errors, required=True, rows=6, help_text='Do not include sensitive personal or financial information.')}
{v.checkbox_field('reply_consent', 'I consent to SHIVA storing this enquiry and using my name and email to respond to this request.', flag('reply_consent'), field_id=f'{prefix}-reply-consent', errors=active_errors, required=True)}
</div></fieldset><button class="button button--primary" type="submit">Send enquiry</button></form>"""


def contact(request, settings, values, errors) -> str:
    general = _contact_form_html(
        kind="general", title="Contact form", intro="Use this form for a general platform enquiry.",
        inquiry_type="general", values=values, errors=errors, prefix="general",
    )
    business = _contact_form_html(
        kind="business", title="Business inquiry form", intro="Use this form for a professional or business enquiry.",
        inquiry_type="business", values=values, errors=errors, prefix="business", subject_default="Business enquiry",
    )
    body = f"""<section class="page-hero page-hero--contact"><span class="eyebrow">Contact</span><h1>Professional enquiries.</h1>
<p>Contact details are operator-configured and shown only once supplied. No address, phone number, or email is invented by this website.</p></section>
<section class="contact-layout"><div class="contact-primary">{v.contact_details_block(settings)}<div class="form-stack">{general}{business}</div></div>
<aside class="contact-aside"><span class="eyebrow">Scope</span><h2>What SHIVA can assist with</h2><ul><li>Platform and listing questions</li><li>Buyer and seller process questions</li><li>Business enquiries supplied through the form</li></ul>
<p>SHIVA does not provide payment escrow, shipping services, transaction guarantees, or authentication of third-party claims.</p></aside></section>"""
    return page(
        request,
        title="Contact",
        description="Contact SHIVA HAIR COMPANY through a professional enquiry form. Public email and WhatsApp details appear only when configured by the operator.",
        body=body,
        active="contact",
        page_class="page--contact",
    )


def report_listing(request, row, values, errors) -> str:
    listing_id = v.rget(row, "id")
    title = v.rget(row, "title", "Listing")
    def val(name: str) -> str:
        return str(values.get(name, "") or "")
    body = f"""<section class="narrow-page"><nav class="breadcrumb" aria-label="Breadcrumb"><a href="/listing/{e(listing_id)}">Listing</a><span aria-hidden="true">/</span><span>Report</span></nav>
<span class="eyebrow">Moderation</span><h1>Report a suspicious listing</h1><p>You are reporting <strong>{e(title)}</strong>. Reports are reviewed privately by SHIVA administrators.</p>
<form class="form" action="/report/{e(listing_id)}" method="post">{v.form_protection()}<div class="form-grid">
{v.select_field('reason', 'Reason', forms.REPORT_REASONS, val('reason'), errors=errors, required=True, placeholder='Select')}
{v.input_field('reporter_email', 'Your email (optional)', val('reporter_email'), field_type='email', errors=errors, autocomplete='email')}
{v.textarea_field('details', 'Details', val('details'), errors=errors, required=True, rows=6, help_text='Describe the specific concern. Do not include sensitive personal information.')}
</div><button class="button button--primary" type="submit">Submit Report</button></form>
<p class="legal-note">Submitting a report does not constitute a transaction dispute or a determination that a listing is inaccurate.</p></section>"""
    return page(
        request,
        title="Report Listing",
        description="Report a suspicious SHIVA marketplace listing for administrator review.",
        body=body,
        active="marketplace",
        page_class="page--narrow",
        noindex=True,
    )


def manage_listing(request, row, values, options, photo_rows, inquiries, manage_url: str, errors=None) -> str:
    errors = errors or {}
    status = v.rget(row, "status", "pending")
    listing_id = v.rget(row, "id")
    inquiry_cards = []
    for inquiry in inquiries:
        buyer_email = v.rget(inquiry, "sender_email")
        reply_subject = urllib.parse.quote("Re: Your SHIVA listing enquiry")
        inquiry_cards.append(
            '<article class="manage-inquiry"><div class="manage-inquiry__head">'
            f'<span class="eyebrow">Inquiry · {e(forms.format_date(v.rget(inquiry, "created_at")))}</span>{v.status_badge(v.rget(inquiry, "status", "new"))}</div>'
            f'<h3>{e(v.rget(inquiry, "sender_name"))}</h3>{forms.paragraphs(v.rget(inquiry, "message"))}'
            f'<p><a class="text-link" href="mailto:{e(buyer_email)}?subject={e(reply_subject)}">Reply directly by email</a></p>'
            f'<form action="/manage/{e(manage_url.rsplit("/", 1)[-1])}/inquiry/{e(v.rget(inquiry, "id"))}" method="post">{v.form_protection()}'
            '<label class="inline-label">Status <select name="status"><option value="new">New</option><option value="read">Read</option><option value="resolved">Resolved</option></select></label>'
            '<button class="button button--small button--outline" type="submit">Update</button></form></article>'
        )
    if not inquiry_cards:
        inquiry_cards.append('<p class="legal-note">No buyer introductions have been recorded for this listing.</p>')
    body = f"""<section class="manage-head"><span class="eyebrow">Private seller management</span><h1>{e(v.rget(row, 'title'))}</h1>
<p>Reference <code>{e(listing_id)}</code> · {v.status_badge(status)}</p>
<div class="confirmation__token"><label for="manage-url">Your private management link</label><div class="copy-row"><input id="manage-url" type="text" value="{e(manage_url)}" readonly data-copy-source><button class="button button--dark button--small" type="button" data-copy-button>Copy link</button></div><p>Do not share this capability link.</p></div>
<p class="legal-note">Editing an approved listing returns it to review. Buyer introductions are visible only here and to administrators.</p></section>
{listing_form_html(action=f'/manage/{e(manage_url.rsplit("/", 1)[-1])}', values=values, errors=errors, options=options, mode='manage', photo_rows=photo_rows)}
<section class="manage-section"><span class="eyebrow">Private introductions</span><h2>Buyer inquiries</h2><div class="manage-inquiries">{"".join(inquiry_cards)}</div></section>
<section class="manage-section manage-section--danger"><span class="eyebrow">Withdraw</span><h2>Remove from marketplace</h2><p>Withdrawing hides the listing from public view. The record is retained for moderation history.</p>
<form action="/manage/{e(manage_url.rsplit("/", 1)[-1])}/withdraw" method="post">{v.form_protection()}<button class="button button--danger" type="submit" data-confirm="Withdraw this listing?">Withdraw Listing</button></form></section>"""
    return page(
        request,
        title="Manage Listing",
        description="Private seller listing management area.",
        body=body,
        page_class="page--manage",
        noindex=True,
    )


def not_found(request) -> str:
    body = '<section class="narrow-page"><span class="eyebrow">404</span><h1>Page or listing not found.</h1><p>The link may be stale, or a listing may have been withdrawn or removed during moderation.</p><div class="button-row"><a class="button button--primary" href="/marketplace">Explore Marketplace</a><a class="button button--outline" href="/">Return Home</a></div></section>'
    return page(
        request,
        title="Not Found",
        description="The requested SHIVA page or listing is not available.",
        body=body,
        page_class="page--narrow",
        noindex=True,
    )
